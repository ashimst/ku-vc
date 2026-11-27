"""OpenID4VCI issuance against Inji Certify.

Flow (all synthetic, local):
  1. ku-auth issues an RS256 access token with sub=<student_id> and the credential scope.
  2. Inji Certify hands out a c_nonce.
  3. The holder signs a proof-of-possession JWT (ES256, did:jwk) over that nonce.
  4. Inji Certify runs the scope's SQL query (PostgresDataProviderPlugin), fills the
     Velocity template, appends a BitstringStatusListEntry and signs (Ed25519Signature2020).

POC shortcut: the holder key is generated here (a "demo wallet"). In production the
student's wallet (Inji Web / Inji Wallet) holds the key and runs steps 2-3 itself.
"""
import base64
import json
import time

import jwt
import requests
from cryptography.hazmat.primitives.asymmetric import ec

from . import config
from .credentials import get_type


class IssuanceError(RuntimeError):
    pass


def _b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def new_holder_key():
    """Create a P-256 holder key and its did:jwk (with #0 fragment)."""
    priv = ec.generate_private_key(ec.SECP256R1())
    pub = priv.public_key().public_numbers()
    jwk = {"kty": "EC", "crv": "P-256",
           "x": _b64u(pub.x.to_bytes(32, "big")), "y": _b64u(pub.y.to_bytes(32, "big"))}
    did_jwk = "did:jwk:" + _b64u(json.dumps(jwk, separators=(",", ":")).encode()) + "#0"
    return priv, did_jwk


def get_access_token(student_id: str, scope: str) -> str:
    r = requests.post(f"{config.AUTH_URL}/oauth/token",
                      data={"grant_type": "client_credentials", "student_id": student_id, "scope": scope},
                      timeout=config.HTTP_TIMEOUT)
    if r.status_code != 200:
        raise IssuanceError(f"ku-auth token request failed ({r.status_code}): {r.text[:200]}")
    return r.json()["access_token"]


def issue_credential(student_id: str, credential_type: str) -> dict:
    """Issue one KU credential for a student and return the signed VC (dict)."""
    ctype = get_type(credential_type)
    token = get_access_token(student_id, ctype.scope)
    priv, did_jwk = new_holder_key()
    nonce = requests.post(f"{config.CERTIFY_URL}/nonce", timeout=config.HTTP_TIMEOUT).json()["c_nonce"]
    proof = jwt.encode({"aud": config.PROOF_AUDIENCE, "iat": int(time.time()), "nonce": nonce},
                       priv, algorithm="ES256",
                       headers={"typ": "openid4vci-proof+jwt", "kid": did_jwk})
    r = requests.post(f"{config.CERTIFY_URL}/issuance/credential",
                      headers={"Authorization": f"Bearer {token}"},
                      json={"credential_configuration_id": ctype.config_id, "proofs": {"jwt": [proof]}},
                      timeout=config.HTTP_TIMEOUT)
    if r.status_code != 200:
        detail = r.text[:300]
        if "ERROR_FETCHING_DATA_RECORD_FROM_TABLE" in detail:
            detail = "No issuable record: the student does not exist, is deactivated, or has no health card."
        raise IssuanceError(f"Inji Certify refused issuance ({r.status_code}): {detail}")
    data = r.json()
    return data["credential"] if "credential" in data else data["credentials"][0]["credential"]
