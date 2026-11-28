"""KU student wallet: backend relay for the in-browser wallet (its own service, port 8503).

The wallet itself runs in the student's browser (static/wallet.js):
  * it creates the holder key with WebCrypto (P-256, non-extractable, kept in IndexedDB),
  * it signs the OpenID4VCI proof of possession on the device,
  * it stores the signed credentials on the device (localStorage).

This module only relays the calls a browser cannot make directly, because ku-auth's token
endpoint and Inji Certify sit on the internal Docker network (the same job Mimoto does for
Inji Web). It never sees the holder's private key, and it has no database: KU's record
of what it issued is Inji Certify's own ledger. Every response includes what was sent and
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
from kuvc.credentials import CREDENTIAL_TYPES
from kuvc.verifier import STATUS_TEXT, verify_credential

log = logging.getLogger("wallet")
router = APIRouter(prefix="/api", tags=["wallet"])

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
        if conf.get("format") != "ldp_vc":
            continue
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
    code_verifier: str = ""


@router.post("/token")
def token(body: TokenRequest):
    """Step 3: exchange the authorization code (and PKCE code_verifier) for an access token."""
    t0 = time.perf_counter()
    form = {"grant_type": "authorization_code", "code": body.code}
    if body.code_verifier:
        form["code_verifier"] = body.code_verifier
    r = requests.post(f"{config.AUTH_URL}/oauth/token",
                      data=form,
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
    """Step 6: Inji Certify checks token + proof, reads PostgreSQL, signs the credential
    (and records it in its own ledger, which is how the Issuer portal can later revoke it)."""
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
    if isinstance(vc, str):
        issuer_jwt = vc.split("~")[0]
        claims = jwt.decode(issuer_jwt, options={"verify_signature": False})
        return {"ms": ms, "credential": vc,
                "shown": {"format": "dc+sd-jwt", "vct": claims.get("vct"), "issuer": claims.get("iss"),
                          "student_id": claims.get("student_id"),
                          "disclosures": max(0, len([p for p in vc.split("~")[1:] if p])),
                          "jwt_preview": _short(issuer_jwt, 48)}}
    proof = vc.get("proof", {})
    return {"ms": ms, "credential": vc,
            "shown": {"type": vc.get("type"), "issuer": vc.get("issuer"),
                      "validFrom": vc.get("validFrom"), "validUntil": vc.get("validUntil"),
                      "credentialSubject.id (your device key)": vc.get("credentialSubject", {}).get("id"),
                      "credentialStatus": vc.get("credentialStatus"),
                      "proof": {k: proof.get(k) for k in ("type", "created", "verificationMethod", "proofPurpose")},
                      "proofValue": _short(proof.get("proofValue", ""), 40)}}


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


# --------------------------------------------------------------------------- presentations (OpenID4VP)
# Inji Verify is on the internal network; the desk's request names it by its public addresses.
# Only these prefixes are relayed (the relay is not an open proxy).
_VERIFY_PUBLIC = [config.PUBLIC_VERIFY_API_URL, f"{config.PUBLIC_VERIFY_UI_URL}/v1/verify"]


def _internal_verify_url(url: str) -> str:
    for prefix in _VERIFY_PUBLIC:
        if url.startswith(prefix + "/"):
            return config.VERIFY_URL + url[len(prefix):]
    raise HTTPException(400, "This wallet only answers requests from KU's Inji Verify.")


def _b64json(segment: str) -> dict:
    import base64
    import json
    return json.loads(base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4)))


def _b58decode(s: str) -> bytes:
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    num = 0
    for ch in s:
        num = num * 58 + alphabet.index(ch)
    out = num.to_bytes((num.bit_length() + 7) // 8, "big") if num else b""
    pad = len(s) - len(s.lstrip("1"))
    return b"\x00" * pad + out


def _verify_vp_request_jwt(raw_jwt: str, header: dict) -> bool:
    """Verify EdDSA signature of Inji Verify's VP request JWT against /did.json."""
    import base64
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    parts = raw_jwt.strip().split(".")
    if len(parts) != 3 or header.get("alg") != "EdDSA":
        return False
    did_resp = requests.get(f"{config.VERIFY_URL}/did.json", timeout=config.HTTP_TIMEOUT)
    if did_resp.status_code != 200:
        return False
    did_doc = did_resp.json()
    kid = header.get("kid", "")
    methods = did_doc.get("verificationMethod", [])
    vm = next((m for m in methods if m.get("id") == kid), methods[0] if methods else None)
    if not vm or not str(vm.get("publicKeyMultibase", "")).startswith("z"):
        return False
    raw = _b58decode(vm["publicKeyMultibase"][1:])
    if raw[:2] == b"\xed\x01":
        raw = raw[2:]
    if len(raw) != 32:
        return False
    sig = base64.urlsafe_b64decode(parts[2] + "=" * (-len(parts[2]) % 4))
    signing_input = f"{parts[0]}.{parts[1]}".encode("ascii")
    try:
        Ed25519PublicKey.from_public_bytes(raw).verify(sig, signing_input)
        return True
    except Exception:
        return False


@router.get("/vp-request")
def vp_request(request_uri: str):
    """Fetch a desk's signed request object (JWT) and cryptographically verify its EdDSA signature."""
    t0 = time.perf_counter()
    try:
        r = requests.get(_internal_verify_url(request_uri), timeout=config.HTTP_TIMEOUT)
    except requests.RequestException as e:
        raise HTTPException(502, f"The verifier did not answer: {e}") from e
    if r.status_code != 200:
        raise HTTPException(404, "This request has expired or does not exist. Ask the desk for a new one.")
    raw_jwt = r.text.strip()
    parts = raw_jwt.split(".")
    header, payload = _b64json(parts[0]), _b64json(parts[1])
    sig_ok = _verify_vp_request_jwt(raw_jwt, header)
    return {"ms": _ms(t0), "header": header, "request": payload,
            "signature_checked": sig_ok}


class VPSubmit(BaseModel):
    response_uri: str
    state: str
    vp_token: str = ""
    error: str = ""          # e.g. "access_denied" when the student declines


@router.post("/vp-submit")
def vp_submit(body: VPSubmit):
    """direct_post the signed presentation(s) to the verifier's response_uri."""
    t0 = time.perf_counter()
    form = {"state": body.state, **({"error": body.error} if body.error else {"vp_token": body.vp_token})}
    r = requests.post(_internal_verify_url(body.response_uri), data=form, timeout=config.HTTP_TIMEOUT)
    detail = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"body": r.text[:300]}
    return {"ms": _ms(t0), "status": r.status_code, "accepted": r.status_code == 200, "detail": detail}


@router.get("/context")
def context(url: str):
    """Pinned JSON-LD contexts (kuvc/contexts) for the in-browser canonicalisation. Pinned only."""
    from kuvc.presentation import CONTEXTS_DIR, context_filename
    path = CONTEXTS_DIR / context_filename(url)
    if not path.is_file():
        raise HTTPException(404, f"Context not pinned in this wallet: {url}")
    return Response(path.read_text(encoding="utf-8"), media_type="application/ld+json",
                    headers={"Cache-Control": "public, max-age=86400"})
