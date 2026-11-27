"""KU student wallet — the holder's app (port 8503).

A separate service, and therefore a separate browser origin, from the verifier desks (8502),
the issuer (8501) and the demo home (8500). That matters: the wallet keeps the student's
credentials and holder key in this origin's browser storage, which pages from other origins
cannot read or use.

  /           the wallet (static/wallet.js does the OpenID4VCI work in the browser)
  /callback   where KU's sign-in page returns the student
  /present    a verifier desk's presentation request (OpenID4VP), opened from its QR code / link
  /api/*      relay to ku-auth and Inji Certify (relay.py); no database

Run (in Docker): uvicorn --app-dir /app/student-wallet app:app --port 8503
Apache 2.0 License. SYNTHETIC DATA ONLY.
"""
import logging
from pathlib import Path

import requests
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

import kuvc
from kuvc import config, web
from kuvc.credentials import CLAIM_LABELS, CREDENTIAL_TYPES

import relay

log = logging.getLogger("student-wallet")
HERE = Path(__file__).resolve().parent

app = FastAPI(title="KU student wallet", version=kuvc.__version__, docs_url="/api/docs", redoc_url=None)
templates = web.setup(app, HERE, "wallet")
app.include_router(relay.router)

# What each card shows on its face in the wallet.
FACES = {"KUStudentIDCredential": ("full_name", "student_id", "school", "programme", "valid_until"),
         "KUStudentHealthCredential": ("student_id", "blood_group", "allergies", "fitness_for_sports", "last_checkup_date"),
         "KUStudentFitnessCredential": ("full_name", "school", "fitness_for_sports", "valid_until")}


def verifier_desks() -> list[dict]:
    """The verifier's public desk directory (what a student could 'present to')."""
    try:
        r = requests.get(f"{config.VERIFIER_INTERNAL_URL}/api/desks", timeout=5)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        log.warning("verifier desk directory unavailable: %s", e)
        return []


@app.get("/health")
def health():
    return {"status": "UP"}


@app.get("/", response_class=HTMLResponse)
@app.get("/callback", response_class=HTMLResponse)
@app.get("/present", response_class=HTMLResponse)
def wallet_page(request: Request):
    ctx = {
        "active": "wallet",
        "label_map": {k: list(v) for k, v in CLAIM_LABELS.items()},
        "wallet_types": {cid: {"label_en": t.label_en, "label_ne": t.label_ne, "color": t.color,
                               "face": list(FACES.get(cid, t.claims))} for cid, t in CREDENTIAL_TYPES.items()},
        "wallet_desks": [{"id": d["id"], "title_en": d["title_en"], "title_ne": d["title_ne"], "accepts": d["accepts"]}
                         for d in verifier_desks()],
    }
    return templates.TemplateResponse(request, "wallet.html", ctx)
