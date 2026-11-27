"""KU-VC demo home + documentation (port 8500).

The presenter's starting point: the three roles, a suggested demo path, and every project
document rendered with its diagrams (docs.py). It links to the separate apps:
issuer portal (8501), verifier desks (8502) and student wallet (8503). It holds no data.

Run (in Docker): uvicorn --app-dir /app/demo-home app:app --port 8500
Apache 2.0 License.
"""
import logging
from pathlib import Path

import requests
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

import kuvc
from kuvc import config, web

import docs

log = logging.getLogger("demo-home")
HERE = Path(__file__).resolve().parent

# /docs is our documentation, so FastAPI's API explorer lives at /api/docs
app = FastAPI(title="KU-VC demo home", version=kuvc.__version__, docs_url="/api/docs", redoc_url=None)
templates = web.setup(app, HERE, "home")
docs.register(app, templates)


def verifier_desks() -> list[dict]:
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
def hub(request: Request):
    return templates.TemplateResponse(request, "hub.html", {"desks": verifier_desks(), "active": "home"})
