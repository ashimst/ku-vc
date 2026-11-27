"""Revocation through Inji Certify's Bitstring Status List API.

`POST /v1/certify/credentials/status` records a status transaction; Certify's batch
job (every minute by default) re-signs the status list credential, after which
Inji Verify reports the VC as REVOKED.

rc.1 quirks handled here:
  * `statusListCredential` must be the status list's database ID (the last path
    segment of the URL in the VC), not the full URL.
  * `id` must be omitted (if sent, it must equal statusListCredential).
"""
import requests

from . import config


class RevocationError(RuntimeError):
    pass


def status_entry(vc: dict) -> dict | None:
    cs = vc.get("credentialStatus")
    if isinstance(cs, list):
        cs = next((c for c in cs if c.get("statusPurpose") == "revocation"), None)
    return cs


def set_revoked(vc: dict, revoked: bool = True) -> dict:
    """Revoke (or un-revoke) a VC. Returns Certify's response."""
    cs = status_entry(vc)
    if not cs:
        raise RevocationError("This credential has no credentialStatus, so it cannot be revoked.")
    return set_slot_revoked(cs["statusListCredential"], int(cs["statusListIndex"]), revoked)


def set_slot_revoked(status_list: str, index: int, revoked: bool = True) -> dict:
    """Revoke by status-list slot. Used for credentials KU no longer holds a copy of
    (the student's own wallet, Inji Web), found through Inji Certify's ledger."""
    body = {
        "credentialStatus": {
            "type": "BitstringStatusListEntry",
            "statusPurpose": "revocation",
            "statusListIndex": int(index),
            "statusListCredential": status_list.rstrip("/").rsplit("/", 1)[-1],
        },
        "status": revoked,
    }
    r = requests.post(f"{config.CERTIFY_URL}/credentials/status", json=body, timeout=config.HTTP_TIMEOUT)
    data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    if r.status_code != 200 or data.get("errors"):
        raise RevocationError(f"Inji Certify rejected the status update ({r.status_code}): {r.text[:300]}")
    return data
