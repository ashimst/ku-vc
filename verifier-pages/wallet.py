"""KU student wallet: backend relay for the in-browser wallet at /wallet.

The wallet itself runs in the student's browser (static/wallet.js):
  * it creates the holder key with WebCrypto (P-256, non-extractable, kept in IndexedDB),
  * it signs the OpenID4VCI proof of possession on the device,
  * it stores the signed credentials on the device (localStorage).

This module only relays the calls a browser cannot make directly, because ku-auth's token
endpoint and Inji Certify sit on the internal Docker network (the same job Mimoto does for
Inji Web). It never sees the holder's private key. Every response includes what was sent and
received, so the wallet can show the issuance step by step.

Apache 2.0 License. SYNTHETIC DATA ONLY.
"""
import logging
import time

import jwt
import requests
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from kuvc import config, qr
from kuvc.credentials import CREDENTIAL_TYPES, type_of
from kuvc.verifier import STATUS_TEXT, verify_credential

log = logging.getLogger("wallet")
router = APIRouter(prefix="/wallet/api", tags=["wallet"])

METADATA_URL = f"{config.CERTIFY_URL}/.well-known/openid-credential-issuer"


def _ms(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


def _redact_token(tok: str) -> str:
    return tok[:18] + "…" + tok[-8:] if len(tok) > 40 else tok


def _short(value, limit: int = 90):
    """Shorten long strings (photos, signatures) for on-screen display."""
    if isinstance(value, str) and len(value) > limit:
        return value[:limit] + f"… ({len(value):,} chars)"
    if isinstance(value, dict):
        return {k: _short(v, limit) for k, v in value.items()}
    if isinstance(value, list):
        return [_short(v, limit) for v in value]
    return value


@router.get("/issuer")
def issuer_metadata():
    """Step 1: discover what KU can issue (OpenID4VCI credential issuer metadata)."""
    t0 = time.perf_counter()
    try:
        r = requests.get(METADATA_URL, timeout=config.HTTP_TIMEOUT)
        r.raise_for_status()
        md = r.json()
    except requests.RequestException as e:
        raise HTTPException(502, f"Inji Certify metadata unavailable: {e}") from e
    offers = []
    for cid, conf in md.get("credential_configurations_supported", {}).items():
        t = CREDENTIAL_TYPES.get(cid)
        offers.append({"id": cid, "scope": conf.get("scope"),
                       "label_en": t.label_en if t else cid, "label_ne": t.label_ne if t else cid,
                       "format": conf.get("format")})
    order = list(CREDENTIAL_TYPES)
    offers.sort(key=lambda o: order.index(o["id"]) if o["id"] in order else 99)
    return {"ms": _ms(t0), "url": "https://certify-nginx/.well-known/openid-credential-issuer",
            "credential_issuer": md.get("credential_issuer"),
            "credential_endpoint": md.get("credential_endpoint"),
            "authorization_servers": md.get("authorization_servers"),
            "offers": offers,
            "authorize_url": f"{config.PUBLIC_AUTH_URL}/authorize",
            "proof_audience": config.PROOF_AUDIENCE}


class TokenRequest(BaseModel):
    code: str


@router.post("/token")
def token(body: TokenRequest):
    """Step 3: exchange the authorization code from the KU login for an access token."""
    t0 = time.perf_counter()
    r = requests.post(f"{config.AUTH_URL}/oauth/token",
                      data={"grant_type": "authorization_code", "code": body.code},
                      timeout=config.HTTP_TIMEOUT)
    if r.status_code != 200:
        raise HTTPException(400, "The sign-in code was not accepted (already used or expired). Start again.")
    data = r.json()
    claims = jwt.decode(data["access_token"], options={"verify_signature": False})
    return {"ms": _ms(t0), "access_token": data["access_token"],
            "shown": {"access_token": _redact_token(data["access_token"]),
                      "claims": {k: claims.get(k) for k in ("iss", "sub", "aud", "scope", "exp")}}}


@router.post("/nonce")
def nonce():
    """Step 4: a fresh c_nonce from Inji Certify, which the proof must sign."""
    t0 = time.perf_counter()
    r = requests.post(f"{config.CERTIFY_URL}/nonce", timeout=config.HTTP_TIMEOUT)
    if r.status_code != 200:
        raise HTTPException(502, f"Inji Certify nonce failed ({r.status_code})")
    return {"ms": _ms(t0), "c_nonce": r.json()["c_nonce"]}


class CredentialRequest(BaseModel):
    access_token: str
    credential_configuration_id: str
    proof: str


@router.post("/credential")
def credential(body: CredentialRequest):
    """Step 6: Inji Certify checks token + proof, reads PostgreSQL, signs the credential."""
    t0 = time.perf_counter()
    r = requests.post(f"{config.CERTIFY_URL}/issuance/credential",
                      headers={"Authorization": f"Bearer {body.access_token}"},
                      json={"credential_configuration_id": body.credential_configuration_id,
                            "proofs": {"jwt": [body.proof]}},
                      timeout=config.HTTP_TIMEOUT)
    if r.status_code != 200:
        detail = r.text[:300]
        if "ERROR_FETCHING_DATA_RECORD_FROM_TABLE" in detail:
            detail = "KU has no issuable record for this student (unknown, deactivated, or no health card)."
        raise HTTPException(400, f"Inji Certify refused: {detail}")
    data = r.json()
    vc = data["credential"] if "credential" in data else data["credentials"][0]["credential"]
    ms = _ms(t0)
    sub = jwt.decode(body.access_token, options={"verify_signature": False}).get("sub", "")
    _record(vc, sub)
    proof = vc.get("proof", {})
    return {"ms": ms, "credential": vc,
            "shown": {"type": vc.get("type"), "issuer": vc.get("issuer"),
                      "validFrom": vc.get("validFrom"), "validUntil": vc.get("validUntil"),
                      "credentialSubject.id (your device key)": vc.get("credentialSubject", {}).get("id"),
                      "credentialStatus": vc.get("credentialStatus"),
                      "proof": {k: proof.get(k) for k in ("type", "created", "verificationMethod", "proofPurpose")},
                      "proofValue": _short(proof.get("proofValue", ""), 40)}}


def _record(vc: dict, token_sub: str) -> None:
    """Issuer-side register of what was issued (needed to revoke later). Best effort."""
    try:
        from kuvc.db import IssuedCredential, session
        cs = vc.get("credentialStatus") or {}
        if isinstance(cs, list):
            cs = cs[0] if cs else {}
        ctype = type_of(vc)
        with session() as s:
            s.add(IssuedCredential(
                credential_id=vc.get("id", ""),
                student_id=vc.get("credentialSubject", {}).get("student_id") or token_sub,
                credential_type=ctype.config_id if ctype else "UNKNOWN",
                status_list_credential=cs.get("statusListCredential"),
                status_list_index=int(cs["statusListIndex"]) if cs.get("statusListIndex") else None,
                valid_until=vc.get("validUntil"), vc_json=vc, channel="wallet"))
    except Exception as e:  # noqa: BLE001
        log.warning("could not record wallet issuance: %s", e)


class VCBody(BaseModel):
    vc: dict


@router.post("/qr")
def qr_svg(body: VCBody):
    """PixelPass QR of a credential the wallet holds (for showing to a desk's camera)."""
    return Response(qr.svg(qr.encode(body.vc)), media_type="image/svg+xml")


@router.post("/status")
def status(body: VCBody):
    """Wallet-side check: is my credential still valid? (Inji Verify; not logged as a desk visit.)"""
    res = verify_credential(body.vc)
    en, ne = STATUS_TEXT.get(res.status, (res.status, res.status))
    return {"status": res.status, "ok": res.ok, "en": en, "ne": ne, "ms": res.duration_ms}
