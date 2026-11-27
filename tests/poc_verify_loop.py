#!/usr/bin/env python3
"""
Phase 1 POC End-to-End Verification Script:
1. Authenticates synthetic students via KU Student Mock Auth Server (sub=student_id)
2. Issues KUStudentIDCredential & KUStudentHealthCredential via Inji Certify (MockCSVDataProviderPlugin)
3. Runs tests (a) valid, (b) tampered, (c) expired against Inji Verify Service
Apache 2.0 License
"""
import base64
import copy
import json
import time
from pathlib import Path

import jwt
import requests
from cryptography.hazmat.primitives.asymmetric import ec

AUTH_URL = "http://localhost:8088/oauth/token"
CERTIFY_BASE = "http://localhost:8090/v1/certify"
VERIFY_URL = "http://localhost:8080/v1/verify/vc-verification"


def make_holder_key():
    priv = ec.generate_private_key(ec.SECP256R1())
    pub = priv.public_key().public_numbers()
    def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    jwk = {"kty": "EC", "crv": "P-256", "x": b64u(pub.x.to_bytes(32, "big")), "y": b64u(pub.y.to_bytes(32, "big"))}
    did_jwk = "did:jwk:" + b64u(json.dumps(jwk, separators=(",", ":")).encode()) + "#0"
    return priv, did_jwk


def issue_vc(student_id: str, config_id: str, scope: str) -> dict:
    priv, did_jwk = make_holder_key()
    tok = requests.post(
        AUTH_URL,
        data={"grant_type": "client_credentials", "student_id": student_id, "scope": scope},
        timeout=15,
    )
    tok.raise_for_status()
    access_token = tok.json()["access_token"]

    c_nonce = requests.post(f"{CERTIFY_BASE}/nonce", timeout=15).json()["c_nonce"]
    proof_jwt = jwt.encode(
        {"aud": "http://certify-nginx:80", "iat": int(time.time()), "nonce": c_nonce},
        priv,
        algorithm="ES256",
        headers={"typ": "openid4vci-proof+jwt", "kid": did_jwk},
    )
    vc_resp = requests.post(
        f"{CERTIFY_BASE}/issuance/credential",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"credential_configuration_id": config_id, "proofs": {"jwt": [proof_jwt]}},
        timeout=15,
    )
    if vc_resp.status_code != 200:
        raise RuntimeError(f"Issuance failed ({vc_resp.status_code}): {vc_resp.text}")
    data = vc_resp.json()
    return data["credential"] if "credential" in data else data["credentials"][0]["credential"]


def verify_vc(vc: dict) -> dict:
    r = requests.post(
        VERIFY_URL,
        headers={"Content-Type": "application/vc+ld+json"},
        data=json.dumps(vc),
        timeout=20,
    )
    r.raise_for_status()
    return r.json()


def main():
    active_id = "KU-2025-SOE-0016"
    expired_id = "KU-2020-SOS-0001"

    print(f"1. Issuing KUStudentIDCredential for {active_id} ...")
    id_vc = issue_vc(active_id, "KUStudentIDCredential", "ku_student_id_vc_ldp")
    print("   Issued ID VC id:", id_vc.get("id"), "| name:", id_vc["credentialSubject"]["full_name"])

    print(f"2. Issuing KUStudentHealthCredential for {active_id} ...")
    health_vc = issue_vc(active_id, "KUStudentHealthCredential", "ku_student_health_vc_ldp")
    print("   Issued Health VC id:", health_vc.get("id"), "| blood_group:", health_vc["credentialSubject"]["blood_group"])

    out = Path("/home/acer/ku-vc/tests/sample_vcs")
    out.mkdir(parents=True, exist_ok=True)
    (out / "valid_student_id.json").write_text(json.dumps(id_vc, indent=2), encoding="utf-8")
    (out / "valid_health_card.json").write_text(json.dumps(health_vc, indent=2), encoding="utf-8")

    # Test (a): Valid credentials verify
    res_id = verify_vc(id_vc)
    res_health = verify_vc(health_vc)
    print("Test (a1) Valid KUStudentIDCredential:", res_id)
    print("Test (a2) Valid KUStudentHealthCredential:", res_health)
    assert res_id.get("verificationStatus") == "SUCCESS", f"Expected SUCCESS, got {res_id}"
    assert res_health.get("verificationStatus") == "SUCCESS", f"Expected SUCCESS, got {res_health}"

    # Test (b): Tampered credential fails
    tampered = copy.deepcopy(id_vc)
    tampered["credentialSubject"]["full_name"] = "Tampered Name"
    res_tampered = verify_vc(tampered)
    print("Test (b) Tampered KUStudentIDCredential:", res_tampered)
    assert res_tampered.get("verificationStatus") != "SUCCESS", "Tampered VC must not succeed!"

    # Test (c): Expired student ID
    exp_vc = issue_vc(expired_id, "KUStudentIDCredential", "ku_student_id_vc_ldp")
    (out / "expired_student_id.json").write_text(json.dumps(exp_vc, indent=2), encoding="utf-8")
    res_exp = verify_vc(exp_vc)
    print("Test (c) Expired student ID (valid_until:", exp_vc["credentialSubject"]["valid_until"], "):", res_exp)

    print("ALL POC CHECKS COMPLETED!")


if __name__ == "__main__":
    main()
