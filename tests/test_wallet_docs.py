"""Student wallet (port 8503: OpenID4VCI authorization-code flow) and documentation (port 8500).

The browser wallet's steps are replayed here in Python: sign in at ku-auth, exchange the code,
get a nonce, sign the proof with a holder key, receive the credential, present it at a desk.
"""
import time
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
import requests

from conftest import ACTIVE, HOME, WALLET, present

AUTH = "http://127.0.0.1:8088"


def wallet_issue(student_id: str, config_id: str, scope: str, key=None):
    """Issue like the browser wallet does. `key` = (private_key, did_jwk_kid) to reuse a holder key."""
    from kuvc.issuer import new_holder_key

    md = requests.get(f"{WALLET}/api/issuer", timeout=30).json()
    assert config_id in [o["id"] for o in md["offers"]]
    assert md["credential_endpoint"].startswith("https://"), "Mimoto/Inji Web needs an https credential endpoint"

    # 1. the student signs in on KU's page; KU redirects back with a code
    r = requests.post(f"{AUTH}/authorize", allow_redirects=False, timeout=10,
                      data={"student_id": student_id, "pin": "2007", "scope": scope, "state": "s1",
                            "redirect_uri": f"{WALLET}/callback"})
    assert r.status_code == 302
    q = parse_qs(urlparse(r.headers["location"]).query)
    assert q["state"] == ["s1"]

    # 2. code -> token, 3. nonce, 4. proof signed with the holder key, 5. credential
    tok = requests.post(f"{WALLET}/api/token", json={"code": q["code"][0]}, timeout=30).json()
    assert tok["shown"]["claims"]["sub"] == student_id
    nonce = requests.post(f"{WALLET}/api/nonce", json={}, timeout=30).json()["c_nonce"]
    priv, did = key or new_holder_key()
    proof = jwt.encode({"aud": md["proof_audience"], "iat": int(time.time()), "nonce": nonce}, priv,
                       algorithm="ES256", headers={"typ": "openid4vci-proof+jwt", "kid": did})
    r = requests.post(f"{WALLET}/api/credential", timeout=60,
                      json={"access_token": tok["access_token"], "credential_configuration_id": config_id,
                            "proof": proof})
    assert r.status_code == 200, r.text
    return r.json()["credential"], did


def test_wallet_issues_credential_bound_to_holder_key():
    vc, did = wallet_issue(ACTIVE, "KUStudentIDCredential", "ku_student_id_vc_ldp")
    assert vc["credentialSubject"]["id"] == did.split("#")[0] or vc["credentialSubject"]["id"] == did
    assert vc["credentialSubject"]["student_id"] == ACTIVE
    assert vc["proof"]["type"] == "Ed25519Signature2020"
    assert "credentialStatus" in vc
    assert present("library", vc)["result"] == "SUCCESS"


def test_wallet_code_cannot_be_reused():
    r = requests.post(f"{AUTH}/authorize", allow_redirects=False, timeout=10,
                      data={"student_id": ACTIVE, "pin": "2007", "scope": "ku_student_id_vc_ldp", "state": "x",
                            "redirect_uri": f"{WALLET}/callback"})
    code = parse_qs(urlparse(r.headers["location"]).query)["code"][0]
    assert requests.post(f"{WALLET}/api/token", json={"code": code}, timeout=30).status_code == 200
    assert requests.post(f"{WALLET}/api/token", json={"code": code}, timeout=30).status_code == 400


def test_wallet_status_and_qr(id_vc):
    s = requests.post(f"{WALLET}/api/status", json={"vc": id_vc}, timeout=60).json()
    assert s["status"] == "SUCCESS" and s["ok"]
    r = requests.post(f"{WALLET}/api/qr", json={"vc": id_vc}, timeout=30)
    assert r.headers["content-type"].startswith("image/svg") and "<svg" in r.text


@pytest.mark.parametrize("base, path, needle", [
    (HOME, "/", "Three roles"),
    (HOME, "/", "Four separate apps"),
    (WALLET, "/", "Issuance, step by step"),
    (HOME, "/docs", "How KU-VC works"),
    (HOME, "/docs/wallets", "Student Wallets"),
    (HOME, "/docs/architecture", 'class="mermaid"'),
    (HOME, "/docs/extending", "VerifierPolicy"),
])
def test_demo_pages(base, path, needle):
    r = requests.get(base + path, timeout=30)
    assert r.status_code == 200 and needle in r.text


def test_docs_only_serves_listed_files():
    assert requests.get(f"{HOME}/docs/..%2Finfra%2F.env", timeout=10).status_code == 404
    assert requests.get(f"{HOME}/docs/not-a-page", timeout=10).status_code == 404
