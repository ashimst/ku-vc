"""End-to-end test of dc+sd-jwt cryptographic selective disclosure in Inji Certify + Inji Verify."""
import base64
import json
import time

import jwt
import requests
from cryptography.hazmat.primitives.asymmetric import ec

from conftest import ACTIVE

AUTH_URL = "http://127.0.0.1:8088/oauth/token"
CERTIFY_BASE = "http://127.0.0.1:8090/v1/certify"
VERIFY_URL = "http://127.0.0.1:8080/v1/verify/vc-verification"


def test_sdjwt_selective_disclosure():
    # 1. Register KUStudentHealthSDJWT config in Inji Certify
    tpl = base64.b64encode(json.dumps({
        "student_id": "${student_id}",
        "blood_group": "${blood_group}",
        "allergies": "${allergies}",
        "vaccinations": "${vaccinations}",
        "fitness_for_sports": "${fitness_for_sports}",
        "last_checkup_date": "${last_checkup_date}",
        "issuing_clinic": "${issuing_clinic}",
    }).encode()).decode()
    payload = {
        "credentialConfigKeyId": "KUStudentHealthSDJWT",
        "vcTemplate": tpl,
        "credentialFormat": "dc+sd-jwt",
        "didUrl": "did:web:ashimst.github.io:ku-vc",
        "keyManagerAppId": "CERTIFY_VC_SIGN_EC_R1",
        "keyManagerRefId": "EC_SECP256R1_SIGN",
        "signatureAlgo": "ES256",
        "sdJwtVct": "KUStudentHealthSDJWT",
        "sdClaim": "$.blood_group,$.allergies,$.vaccinations,$.last_checkup_date,$.issuing_clinic",
        "scope": "ku_student_health_vc_ldp",
        "cryptographicBindingMethodsSupported": ["did:jwk"],
        "proofTypesSupported": {"jwt": {"proof_signing_alg_values_supported": ["RS256", "ES256"]}},
        "metaDataDisplay": [{"name": "KU Health SD-JWT", "locale": "en", "background_color": "#0B5345", "text_color": "#FFFFFF"}],
        "displayOrder": ["student_id", "fitness_for_sports", "blood_group"],
        "sdJwtClaims": {
            "student_id": {"display": [{"name": "Student ID", "locale": "en"}]},
            "fitness_for_sports": {"display": [{"name": "Fitness for Sports", "locale": "en"}]},
            "blood_group": {"display": [{"name": "Blood Group", "locale": "en"}]},
        },
    }
    requests.delete(f"{CERTIFY_BASE}/credential-configurations/KUStudentHealthSDJWT", timeout=10)
    cfg = requests.post(f"{CERTIFY_BASE}/credential-configurations", json=payload, timeout=15)
    assert cfg.status_code in (200, 201), cfg.text

    # 2. Issue dc+sd-jwt for ACTIVE student
    priv = ec.generate_private_key(ec.SECP256R1())
    pub = priv.public_key().public_numbers()
    def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    jwk = {"kty": "EC", "crv": "P-256", "x": b64u(pub.x.to_bytes(32, "big")), "y": b64u(pub.y.to_bytes(32, "big"))}
    did_jwk = "did:jwk:" + b64u(json.dumps(jwk, separators=(",", ":")).encode()) + "#0"

    tok = requests.post(AUTH_URL, data={"grant_type": "client_credentials", "student_id": ACTIVE, "scope": "ku_student_health_vc_ldp"}, timeout=10)
    tok.raise_for_status()
    nonce = requests.post(f"{CERTIFY_BASE}/nonce", timeout=10).json()["c_nonce"]
    proof = jwt.encode({"aud": "https://certify-nginx", "iat": int(time.time()), "nonce": nonce}, priv,
                       algorithm="ES256", headers={"typ": "openid4vci-proof+jwt", "kid": did_jwk})
    iss = requests.post(
        f"{CERTIFY_BASE}/issuance/credential",
        headers={"Authorization": f"Bearer {tok.json()['access_token']}"},
        json={"credential_configuration_id": "KUStudentHealthSDJWT", "proofs": {"jwt": [proof]}},
        timeout=15,
    )
    assert iss.status_code == 200, iss.text
    sd_jwt = iss.json()["credentials"][0]["credential"]
    parts = [p for p in sd_jwt.split("~") if p]
    issuer_jwt, disclosures = parts[0], parts[1:]
    assert len(disclosures) == 5, f"Expected 5 selective disclosures, got {len(disclosures)}"

    # Decode base JWT payload to confirm sensitive medical claims are NOT in plaintext
    claims = jwt.decode(issuer_jwt, options={"verify_signature": False})
    assert claims["student_id"] == ACTIVE
    assert claims["fitness_for_sports"] in ("fit", "unfit")
    for hidden in ("blood_group", "allergies", "vaccinations", "last_checkup_date", "issuing_clinic"):
        assert hidden not in claims

    # 3. Verify with 0 disclosures (employer sees ONLY student_id + fitness_for_sports)
    minimal_sd_jwt = f"{issuer_jwt}~"
    ver = requests.post(VERIFY_URL, headers={"Content-Type": "application/dc+sd-jwt"}, data=minimal_sd_jwt, timeout=15)
    print("Verify minimal SD-JWT:", ver.status_code, ver.text)
    assert ver.status_code == 200
    assert ver.json()["verificationStatus"] == "SUCCESS"
