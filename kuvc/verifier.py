"""Verification against Inji Verify (`POST /v1/verify/vc-verification`).

Inji Verify checks, in one call: the Ed25519Signature2020 proof (resolving the issuer's
did:web on GitHub Pages and the JSON-LD contexts), validity dates, and the
Bitstring Status List entry (revocation).
"""
import json
import time
from dataclasses import dataclass

import requests

from . import config

# Inji Verify statuses, plus ERROR for "could not reach the verifier".
STATUS_TEXT = {
    "SUCCESS": ("Valid", "मान्य"),
    "INVALID": ("Invalid — signature or data tampered", "अमान्य — हस्ताक्षर वा विवरण परिवर्तन गरिएको"),
    "EXPIRED": ("Expired", "म्याद सकिएको"),
    "REVOKED": ("Revoked by the university", "विश्वविद्यालयद्वारा रद्द गरिएको"),
    "ERROR": ("Verifier unavailable", "प्रमाणीकरण सेवा उपलब्ध छैन"),
}


@dataclass
class VerificationResult:
    status: str          # SUCCESS | INVALID | EXPIRED | REVOKED | ERROR
    duration_ms: int
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "SUCCESS"


def verify_credential(vc: dict) -> VerificationResult:
    t0 = time.perf_counter()
    try:
        r = requests.post(f"{config.VERIFY_URL}/vc-verification",
                          headers={"Content-Type": "application/vc+ld+json"},
                          data=json.dumps(vc), timeout=config.HTTP_TIMEOUT)
        ms = int((time.perf_counter() - t0) * 1000)
        if r.status_code != 200:
            return VerificationResult("ERROR", ms, f"HTTP {r.status_code}: {r.text[:200]}")
        return VerificationResult(r.json().get("verificationStatus", "ERROR"), ms)
    except requests.RequestException as e:
        return VerificationResult("ERROR", int((time.perf_counter() - t0) * 1000), str(e)[:200])
