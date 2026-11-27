"""KU Verifier desks — bilingual (English + नेपाली) verifier front-ends.

A separate service (port 8502) from the issuer (8501), the student wallet (8503) and the
demo home (8500). It has its own database (ku_verifier) and no access to KU's.

One FastAPI app serves every policy found in ./policies (see policies/__init__.py).
Each verification:
  1. decodes the input (PixelPass QR text, or VC JSON),
  2. asks Inji Verify to check signature, validity dates and revocation,
  3. checks the credential type is one this verifier accepts,
  4. applies the verifier's business rules,
  5. reveals only the claims the policy allows,
  6. writes an anonymous row to its own log (logbook.py; no student data).

Run (in Docker): uvicorn --app-dir /app/verifier-pages app:app --port 8502
Apache 2.0 License. SYNTHETIC DATA ONLY.
"""
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel

import kuvc
from kuvc import config, qr, web
from kuvc.credentials import CREDENTIAL_TYPES, label, type_of
from kuvc.verifier import STATUS_TEXT, verify_credential
from policies import VerifierPolicy, discover

import logbook
import presentations

log = logging.getLogger("verifier-pages")
HERE = Path(__file__).resolve().parent

app = FastAPI(title="KU Verifier desks", version=kuvc.__version__, docs_url="/api/docs", redoc_url=None)
templates = web.setup(app, HERE, "verifier")

POLICIES: dict[str, VerifierPolicy] = discover()


@dataclass
class Decision:
    accepted: bool
    result: str                     # logged result: SUCCESS / INVALID / EXPIRED / REVOKED / WRONG_TYPE / POLICY_FAILED / DECODE_ERROR / ERROR
    css: str                        # accepted | rejected | revoked | expired
    headline_en: str
    headline_ne: str
    credential_type: str = "UNKNOWN"
    reasons: list[tuple[str, str]] = field(default_factory=list)
    claims: list[dict] = field(default_factory=list)
    checks: list[tuple[bool, str, str]] = field(default_factory=list)
    duration_ms: int = 0

    def as_json(self) -> dict:
        return {"accepted": self.accepted, "result": self.result, "credential_type": self.credential_type,
                "headline": {"en": self.headline_en, "ne": self.headline_ne},
                "reasons": [{"en": en, "ne": ne} for en, ne in self.reasons],
                "disclosed_claims": {c["key"]: c["value"] for c in self.claims},
                "duration_ms": self.duration_ms}


def evaluate(policy: VerifierPolicy, data) -> Decision:
    t0 = time.perf_counter()
    try:
        vc = data if isinstance(data, dict) else qr.decode(data)
    except qr.QRDecodeError as e:
        return Decision(False, "DECODE_ERROR", "rejected", "Unreadable credential", "प्रमाणपत्र पढ्न सकिएन",
                        reasons=[(str(e), "QR वा JSON पढ्न सकिएन")])

    ctype = type_of(vc)
    ctype_id = ctype.config_id if ctype else "UNKNOWN"
    res = verify_credential(vc)
    checks = [(res.status not in ("INVALID", "ERROR"), "Signed by Kathmandu University (did:web), untampered",
               "काठमाडौं विश्वविद्यालयद्वारा हस्ताक्षरित, परिवर्तन नगरिएको"),
              (res.status != "EXPIRED", "Within its validity period", "मान्य अवधिभित्र"),
              (res.status != "REVOKED", "Not revoked by the university", "विश्वविद्यालयद्वारा रद्द नगरिएको")]

    def done(d: Decision) -> Decision:
        d.credential_type, d.checks = ctype_id, checks
        d.duration_ms = int((time.perf_counter() - t0) * 1000)
        return d

    if not res.ok:
        css = {"REVOKED": "revoked", "EXPIRED": "expired"}.get(res.status, "rejected")
        en, ne = STATUS_TEXT.get(res.status, (res.status, res.status))
        reasons = [(en, ne)] + ([(res.detail, res.detail)] if res.detail else [])
        return done(Decision(False, res.status, css, f"Not accepted — {en}", f"अस्वीकृत — {ne}", reasons=reasons))

    accepted_ok = ctype_id in policy.accepts
    checks.append((accepted_ok, "Credential type accepted at this desk", "यो प्रमाणपत्र यहाँ स्वीकार्य छ"))
    if not accepted_ok:
        wanted = ", ".join(CREDENTIAL_TYPES[t].label_en for t in policy.accepts)
        wanted_ne = ", ".join(CREDENTIAL_TYPES[t].label_ne for t in policy.accepts)
        got = ctype.label_en if ctype else "an unknown credential"
        return done(Decision(False, "WRONG_TYPE", "rejected", "Not accepted — wrong credential",
                             "अस्वीकृत — गलत प्रमाणपत्र",
                             reasons=[(f"Genuine {got}, but this desk needs: {wanted}",
                                       f"यहाँ आवश्यक: {wanted_ne}")]))

    subject = vc.get("credentialSubject", {})
    failures = [f for f in (rule(subject) for rule in policy.rules) if f]
    for en, ne in policy.rule_descriptions[1:]:
        checks.append((not failures, en, ne))
    claims = [{"key": k, "value": subject.get(k, ""), "en": label(k), "ne": label(k, "ne")}
              for k in policy.disclose.get(ctype_id, ())]
    if failures:
        return done(Decision(False, "POLICY_FAILED", "rejected", "Not accepted — requirement not met",
                             "अस्वीकृत — सर्त पूरा भएन", reasons=failures, claims=claims))
    return done(Decision(True, "SUCCESS", "accepted", "Accepted — verified KU credential",
                         "स्वीकृत — प्रमाणित KU प्रमाणपत्र", claims=claims))


def record(policy_id: str, d: Decision) -> None:
    """Anonymous row in the verifier's own log."""
    logbook.record(policy_id, d.credential_type, d.result, d.duration_ms)


def _policy(pid: str) -> VerifierPolicy:
    if pid not in POLICIES:
        raise HTTPException(404, f"No verifier called {pid!r}")
    return POLICIES[pid]


@app.get("/health")
def health():
    return {"status": "UP", "verifiers": list(POLICIES)}


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {"policies": POLICIES.values(), "active": "verify"})


@app.get("/verify", include_in_schema=False)
def old_index():
    return RedirectResponse("/", status_code=308)


@app.get("/api/desks")
def desks():
    """Public directory of this verifier's desks (used by the wallet and the demo home)."""
    return [{"id": p.id, "title_en": p.title_en, "title_ne": p.title_ne, "purpose_en": p.purpose_en,
             "accepts": list(p.accepts), "accent": p.accent, "extension": p.is_extension_example,
             "url": f"/verify/{p.id}"} for p in POLICIES.values()]


@app.get("/api/stats")
def stats():
    """Anonymous aggregate statistics (no identifiers), e.g. for the issuer's dashboard."""
    return logbook.stats()


@app.get("/verify/{pid}", response_class=HTMLResponse)
def verify_page(request: Request, pid: str):
    return templates.TemplateResponse(request, "verify.html", {"p": _policy(pid), "decision": None, "active": "verify"})


@app.post("/verify/{pid}", response_class=HTMLResponse)
def verify_form(request: Request, pid: str, qr_data: str = Form(...)):
    """Full-page result: used by the Admin Portal's 'Present to…' buttons (no JS needed)."""
    p = _policy(pid)
    d = evaluate(p, qr_data)
    record(pid, d)
    return templates.TemplateResponse(request, "verify.html", {"p": p, "decision": d, "active": "verify"})


@app.post("/verify/{pid}/result", response_class=HTMLResponse)
def verify_fragment(request: Request, pid: str, qr_data: str = Form(...)):
    """HTML fragment for the in-page scanner."""
    p = _policy(pid)
    d = evaluate(p, qr_data)
    record(pid, d)
    return templates.TemplateResponse(request, "_result.html", {"p": p, "decision": d})


class VerifyRequest(BaseModel):
    data: str | dict


@app.post("/api/verify/{pid}")
def verify_api(pid: str, body: VerifyRequest):
    """Machine API (used by pytest): body {"data": <PixelPass text | VC JSON>}."""
    p = _policy(pid)
    d = evaluate(p, body.data)
    record(pid, d)
    return JSONResponse(d.as_json())


# --------------------------------------------------------------------------- wallet requests (OpenID4VP)
@app.post("/verify/{pid}/request", response_class=HTMLResponse)
def wallet_request(request: Request, pid: str):
    """Start a presentation request for this desk; returns the QR / wallet-link panel."""
    p = _policy(pid)
    try:
        req = presentations.create(p)
    except Exception as e:  # noqa: BLE001
        return HTMLResponse(f'<div class="flash bad">Inji Verify could not create a request: {e}</div>', status_code=502)
    return templates.TemplateResponse(request, "_request.html", {"p": p, "r": req,
                                                                 "qr_svg": qr.svg_text(req["wallet_url"])})


@app.get("/verify/{pid}/request/{txn}", response_class=HTMLResponse)
def wallet_request_result(request: Request, pid: str, txn: str):
    """202 while waiting for the student; 200 with the result card once the wallet has answered."""
    p = _policy(pid)
    d = presentations.check(p, txn, Decision)
    if d is None:
        return HTMLResponse("", status_code=202)
    record(pid, d)
    return templates.TemplateResponse(request, "_result.html", {"p": p, "decision": d, "via_wallet": True})


@app.post("/api/verify/{pid}/request")
def wallet_request_api(pid: str):
    return presentations.create(_policy(pid))


@app.get("/api/verify/{pid}/request/{txn}")
def wallet_request_result_api(pid: str, txn: str):
    p = _policy(pid)
    d = presentations.check(p, txn, Decision)
    if d is None:
        return JSONResponse({"status": "waiting"}, status_code=202)
    record(pid, d)
    return d.as_json()
