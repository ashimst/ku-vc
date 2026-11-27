"""Wallet requests (OpenID4VP): the desk asks, the holder's wallet signs a presentation.

The holder side is kuvc.presentation.build_presentation (Python reference of the browser wallet:
same contexts, same JsonWebSignature2020 / ES256 / did:jwk proof). The desk side is the verifier
service's API. Inji Verify checks credentials, challenge, audience and holder binding.
"""
import base64
import json
import time
from urllib.parse import parse_qs, urlparse

import pytest
import requests

from conftest import ACTIVE, ADMIN, VERIFIER, admin_session, WALLET
from kuvc import presentation as P
from kuvc.issuer import new_holder_key
from test_wallet_docs import wallet_issue

ID, HEALTH = "KUStudentIDCredential", "KUStudentHealthCredential"


@pytest.fixture(scope="module")
def holder():
    """One device key holding a Student ID and a Health Card (like one student's wallet)."""
    key = new_holder_key()
    idvc, _ = wallet_issue(ACTIVE, ID, "ku_student_id_vc_ldp", key)
    hvc, _ = wallet_issue(ACTIVE, HEALTH, "ku_student_health_vc_ldp", key)
    return {"key": key, ID: idvc, HEALTH: hvc}


def open_request(desk: str) -> tuple[str, dict]:
    """Desk creates a request; the 'wallet' fetches it through its relay, as the browser does."""
    r = requests.post(f"{VERIFIER}/api/verify/{desk}/request", timeout=30).json()
    q = parse_qs(urlparse(r["wallet_url"]).query)
    assert urlparse(r["wallet_url"]).netloc.endswith(":8503")          # the link opens the wallet app
    rq = requests.get(f"{WALLET}/api/vp-request", params={"request_uri": q["request_uri"][0]}, timeout=30).json()
    return r["transaction_id"], rq["request"]


def answer(req: dict, vcs_by_query: dict, key) -> requests.Response:
    priv, kid = key
    token = {qid: [P.build_presentation(vcs, priv, kid, req["nonce"], req["client_id"])] for qid, vcs in vcs_by_query.items()}
    return requests.post(f"{WALLET}/api/vp-submit", timeout=60,
                         json={"response_uri": req["response_uri"], "state": req["state"], "vp_token": json.dumps(token)})


def result(desk: str, txn: str) -> dict:
    r = requests.get(f"{VERIFIER}/api/verify/{desk}/request/{txn}", timeout=60)
    assert r.status_code == 200, r.text
    return r.json()


def test_request_waits_until_the_wallet_answers():
    txn, _ = open_request("library")
    assert requests.get(f"{VERIFIER}/api/verify/library/request/{txn}", timeout=30).status_code == 202


def test_library_accepts_presentation_from_the_holder(holder):
    txn, req = open_request("library")
    assert answer(req, {f"q_{ID}": [holder[ID]]}, holder["key"]).json()["accepted"]
    r = result("library", txn)
    assert r["result"] == "SUCCESS" and set(r["disclosed_claims"]) == {"photo", "full_name", "school"}


def test_request_lists_the_fields_the_desk_will_show():
    _, req = open_request("library")
    q = req["dcql_query"]["credentials"][0]
    assert q["meta"]["type_values"] == [[ID]]
    assert [c["path"] for c in q["claims"]] == [["photo"], ["full_name"], ["school"]]


def test_clinic_gets_two_credentials_in_one_request(holder):
    txn, req = open_request("clinic")
    assert {q["id"] for q in req["dcql_query"]["credentials"]} == {f"q_{ID}", f"q_{HEALTH}"}
    answer(req, {f"q_{ID}": [holder[ID]], f"q_{HEALTH}": [holder[HEALTH]]}, holder["key"])
    r = result("clinic", txn)
    assert r["result"] == "SUCCESS"
    assert {"photo", "full_name", "blood_group", "allergies"} <= set(r["disclosed_claims"])


def test_clinic_refuses_an_incomplete_answer(holder):
    txn, req = open_request("clinic")
    assert answer(req, {f"q_{ID}": [holder[ID]]}, holder["key"]).status_code == 200   # relay forwards…
    assert result("clinic", txn)["accepted"] is False                                    # …Inji Verify refuses


def test_replayed_presentation_is_refused(holder):
    _, first = open_request("library")
    priv, kid = holder["key"]
    old_vp = P.build_presentation([holder[ID]], priv, kid, first["nonce"], first["client_id"])
    txn, second = open_request("library")
    requests.post(f"{WALLET}/api/vp-submit", timeout=60, json={"response_uri": second["response_uri"],
                  "state": second["state"], "vp_token": json.dumps({f"q_{ID}": [old_vp]})})
    assert result("library", txn)["accepted"] is False


def test_copied_credential_with_someone_elses_key_is_refused(holder):
    txn, req = open_request("library")
    answer(req, {f"q_{ID}": [holder[ID]]}, new_holder_key())        # thief signs with their own key
    r = result("library", txn)
    assert r["accepted"] is False and r["result"] == "INVALID"
    assert "not presented by the holder" in r["headline"]["en"]


def test_wallet_relay_only_talks_to_ku_verifier():
    r = requests.get(f"{WALLET}/api/vp-request", params={"request_uri": "https://evil.example/req/1"}, timeout=10)
    assert r.status_code == 400
    assert requests.get(f"{WALLET}/api/context", params={"url": "https://evil.example/ctx"}, timeout=10).status_code == 404


def test_browser_and_python_use_the_same_pinned_contexts():
    for url in P.VP_CONTEXT:
        r = requests.get(f"{WALLET}/api/context", params={"url": url}, timeout=10)
        assert r.status_code == 200 and r.json() == P.document_loader(url)["document"]


@pytest.mark.slow
def test_revoked_credential_in_a_presentation_is_reported_revoked():
    key = new_holder_key()
    vc, _ = wallet_issue(ACTIVE, ID, "ku_student_id_vc_ldp", key)
    adm = admin_session()
    rows = adm.get(f"{ADMIN}/api/issued", params={"student_id": ACTIVE}, timeout=30).json()
    lid = next(r["lid"] for r in rows if r["credential_id"] == vc["id"])
    adm.post(f"{ADMIN}/api/issued/{lid}/revoke", timeout=30).raise_for_status()
    deadline = time.time() + 120
    while True:
        txn, req = open_request("library")
        answer(req, {f"q_{ID}": [vc]}, key)
        r = result("library", txn)
        if r["result"] == "REVOKED" or time.time() > deadline:
            break
        time.sleep(10)
    assert r["result"] == "REVOKED"
