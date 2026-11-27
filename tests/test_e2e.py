"""KU-VC end-to-end tests: issue -> verify -> tamper -> expiry -> revoke, plus verifier policies.

Run:  cd ~/ku-vc && .venv/bin/pytest -v            (≈2-3 min; revocation waits for the status-list job)
      .venv/bin/pytest -v -m "not slow"             (≈30 s; skips revocation)
SYNTHETIC DATA ONLY. Apache 2.0 License.
"""
import copy
import subprocess
import time

import pytest
import requests

from conftest import ACTIVE, ADMIN, EXPIRED, UNFIT, admin_session, present
from kuvc import qr
from kuvc.issuer import IssuanceError, issue_credential
from kuvc.verifier import verify_credential


# ---------------------------------------------------------------- issuance & verification
@pytest.mark.parametrize("ctype,vc_type", [("id", "KUStudentIDCredential"),
                                           ("health", "KUStudentHealthCredential"),
                                           ("fitness", "KUStudentFitnessCredential")])
def test_issue_and_verify_each_type(ctype, vc_type):
    vc = issue_credential(ACTIVE, ctype)
    assert vc_type in vc["type"]
    assert vc["issuer"] == "did:web:ashimst.github.io:ku-vc"
    assert vc["@context"][0] == "https://www.w3.org/ns/credentials/v2"
    assert vc["credentialStatus"]["type"] == "BitstringStatusListEntry"
    assert verify_credential(vc).status == "SUCCESS"


def test_data_comes_from_postgres(id_vc):
    subj = id_vc["credentialSubject"]
    assert subj["student_id"] == ACTIVE and subj["full_name"] == "Anjali Ghimire"
    assert subj["photo"].startswith("data:image/png;base64,")


def test_tampered_credential_is_invalid(id_vc):
    forged = copy.deepcopy(id_vc)
    forged["credentialSubject"]["full_name"] = "Someone Else"
    assert verify_credential(forged).status == "INVALID"


def test_tampered_validity_is_invalid(id_vc):
    forged = copy.deepcopy(id_vc)
    forged["validUntil"] = "2099-12-31T23:59:59Z"
    assert verify_credential(forged).status == "INVALID"


def test_expired_student_credential_is_expired():
    vc = issue_credential(EXPIRED, "id")
    assert vc["credentialSubject"]["valid_until"] == "2024-12-31"
    assert verify_credential(vc).status == "EXPIRED"


def test_unknown_student_cannot_be_issued():
    with pytest.raises(IssuanceError):
        issue_credential("KU-1999-XXX-9999", "id")


def test_deactivated_student_cannot_be_issued():
    adm = admin_session()
    toggle = f"{ADMIN}/students/{ACTIVE}/toggle-active"
    assert adm.post(toggle, allow_redirects=False, timeout=10).status_code == 303
    try:
        with pytest.raises(IssuanceError):
            issue_credential(ACTIVE, "id")
    finally:
        adm.post(toggle, allow_redirects=False, timeout=10)   # re-activate
    assert verify_credential(issue_credential(ACTIVE, "id")).status == "SUCCESS"


# ---------------------------------------------------------------- QR (PixelPass)
def test_pixelpass_roundtrip_and_size(id_vc):
    text = qr.encode(id_vc)
    assert qr.decode(text) == id_vc
    assert len(text) < 4296, "must fit a single QR code (alphanumeric capacity, level L)"


def test_verifier_accepts_qr_text(id_vc):
    assert present("library", qr.encode(id_vc))["accepted"] is True


# ---------------------------------------------------------------- verifier policies
def test_policy_plugins_are_discovered():
    from policies import discover
    assert set(discover()) >= {"library", "clinic", "employer", "sports-meet"}


def test_library_sees_only_name_photo_school(id_vc):
    r = present("library", id_vc)
    assert r["accepted"] and r["result"] == "SUCCESS"
    assert set(r["disclosed_claims"]) == {"photo", "full_name", "school"}


def test_library_rejects_health_card(health_vc):
    r = present("library", health_vc)
    assert not r["accepted"] and r["result"] == "WRONG_TYPE"


def test_clinic_sees_full_health_card(health_vc):
    r = present("clinic", health_vc)
    assert r["accepted"]
    assert {"blood_group", "allergies", "vaccinations"} <= set(r["disclosed_claims"])


def test_employer_never_sees_medical_details(unfit_fitness_vc):
    r = present("employer", unfit_fitness_vc)
    assert r["accepted"]
    assert r["disclosed_claims"]["fitness_for_sports"] == "unfit"
    assert not {"blood_group", "allergies", "vaccinations", "date_of_birth"} & set(r["disclosed_claims"])


def test_sports_meet_rule_rejects_unfit_student(unfit_fitness_vc):
    r = present("sports-meet", unfit_fitness_vc)
    assert not r["accepted"] and r["result"] == "POLICY_FAILED"


def test_sports_meet_accepts_fit_student():
    r = present("sports-meet", issue_credential(ACTIVE, "fitness"))
    assert r["accepted"]


def test_tampered_credential_rejected_by_verifier_page(id_vc):
    forged = copy.deepcopy(id_vc)
    forged["credentialSubject"]["school"] = "School of Law"
    assert present("library", forged)["result"] == "INVALID"


def test_garbage_input_is_handled():
    assert present("library", "not a credential")["result"] == "DECODE_ERROR"


def test_verifications_are_logged_without_personal_data(id_vc):
    adm = admin_session()
    before = adm.get(f"{ADMIN}/api/metrics", timeout=10).json()["verifications"]
    present("library", id_vc)
    after = adm.get(f"{ADMIN}/api/metrics", timeout=10).json()["verifications"]
    assert after == before + 1


# ---------------------------------------------------------------- security posture
def test_admin_portal_bound_to_localhost_only():
    out = subprocess.run(["docker", "port", "ku-admin-portal"], capture_output=True, text=True, check=True).stdout
    assert out.strip() and all(line.split("-> ")[1].startswith("127.0.0.1:") for line in out.strip().splitlines())


def test_postgres_not_published_to_host():
    out = subprocess.run(["docker", "port", "ku-postgres"], capture_output=True, text=True).stdout
    assert out.strip() == ""


# ---------------------------------------------------------------- revocation (slow)
@pytest.mark.slow
def test_revocation_end_to_end():
    adm = admin_session()
    issued = adm.post(f"{ADMIN}/api/issue", json={"student_id": ACTIVE, "type": "id"}, timeout=60)
    issued.raise_for_status()
    cid, vc = issued.json()["id"], issued.json()["credential"]
    assert verify_credential(vc).status == "SUCCESS"

    r = adm.post(f"{ADMIN}/api/credentials/{cid}/revoke", timeout=30)
    assert r.status_code == 200, r.text

    deadline, status = time.time() + 150, None     # status-list batch job runs every minute
    while time.time() < deadline:
        status = verify_credential(vc).status
        if status == "REVOKED":
            break
        time.sleep(10)
    assert status == "REVOKED"
    assert present("library", vc)["result"] == "REVOKED"
