"""Tests for real student authentication (PIN + Postgres + PKCE S256),
Admin Portal session authentication, and 100% offline verification via context-cache.
"""
import base64
import hashlib
import json
from urllib.parse import parse_qs, urlparse

import requests

from conftest import ACTIVE, ADMIN, WALLET, admin_session

AUTH = "http://127.0.0.1:8088"
VERIFY_DIRECT = "http://127.0.0.1:8080/v1/verify/vc-verification"


def test_student_auth_rejects_unknown_and_wrong_pin():
    r_unknown = requests.post(
        f"{AUTH}/authorize", allow_redirects=False, timeout=10,
        data={"student_id": "KU-9999-FAKE-0000", "pin": "2007", "scope": "ku_student_id_vc_ldp",
              "state": "s", "redirect_uri": f"{WALLET}/callback"},
    )
    assert r_unknown.status_code == 401

    r_bad_pin = requests.post(
        f"{AUTH}/authorize", allow_redirects=False, timeout=10,
        data={"student_id": ACTIVE, "pin": "0000", "scope": "ku_student_id_vc_ldp",
              "state": "s", "redirect_uri": f"{WALLET}/callback"},
    )
    assert r_bad_pin.status_code == 401


def test_student_auth_enforces_pkce_s256():
    verifier = "ku-vc-pkce-test-verifier-1234567890abcdef"
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")

    r = requests.post(
        f"{AUTH}/authorize", allow_redirects=False, timeout=10,
        data={"student_id": ACTIVE, "pin": "2007", "scope": "ku_student_id_vc_ldp",
              "state": "pkce1", "redirect_uri": f"{WALLET}/callback",
              "code_challenge": challenge, "code_challenge_method": "S256"},
    )
    assert r.status_code == 302
    code = parse_qs(urlparse(r.headers["location"]).query)["code"][0]

    # Wrong verifier must fail
    bad = requests.post(f"{WALLET}/api/token", json={"code": code, "code_verifier": "wrong-verifier"}, timeout=15)
    assert bad.status_code == 400

    # Re-authorize and exchange with matching verifier
    r2 = requests.post(
        f"{AUTH}/authorize", allow_redirects=False, timeout=10,
        data={"student_id": ACTIVE, "pin": "2007", "scope": "ku_student_id_vc_ldp",
              "state": "pkce2", "redirect_uri": f"{WALLET}/callback",
              "code_challenge": challenge, "code_challenge_method": "S256"},
    )
    code2 = parse_qs(urlparse(r2.headers["location"]).query)["code"][0]
    ok = requests.post(f"{WALLET}/api/token", json={"code": code2, "code_verifier": verifier}, timeout=15)
    assert ok.status_code == 200


def test_admin_portal_requires_login():
    assert requests.get(f"{ADMIN}/", allow_redirects=False, timeout=10).status_code == 302
    assert requests.get(f"{ADMIN}/api/metrics", timeout=10).status_code == 401
    bad_login = requests.post(f"{ADMIN}/login", data={"username": "admin", "password": "wrong"}, timeout=10)
    assert bad_login.status_code == 401

    adm = admin_session()
    assert adm.get(f"{ADMIN}/api/metrics", timeout=10).status_code == 200
    assert adm.get(f"{ADMIN}/", timeout=10).status_code == 200


def test_offline_verification_via_context_cache(id_vc):
    # Verify works directly via ku-context-cache (ashimst.github.io, w3id.org, www.w3.org)
    r = requests.post(
        VERIFY_DIRECT,
        headers={"Content-Type": "application/vc+ld+json"},
        data=json.dumps(id_vc),
        timeout=15,
    )
    assert r.status_code == 200
    assert r.json()["verificationStatus"] == "SUCCESS"


def test_wallet_verifies_vp_request_eddsa_signature():
    from kuvc import presentation as vp

    req = vp.create_request([["KUStudentIDCredential"]])
    uri = f"http://localhost:8080/v1/verify/v2/vp-request/{req['requestId']}"
    r = requests.get(f"{WALLET}/api/vp-request", params={"request_uri": uri}, timeout=15)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["signature_checked"] is True
    assert data["header"]["alg"] == "EdDSA"
