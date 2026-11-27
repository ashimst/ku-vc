#!/usr/bin/env python3
"""
Lightweight KU Student Mock OIDC/OAuth2 Authorization Server.
Allows students to log in with their synthetic student_id (e.g. KU-2025-SOE-0016)
and issues RS256 access tokens with sub=<student_id> for Inji Certify
(MockCSVDataProviderPlugin in Phase 1, PostgresDataProviderPlugin in Phase 2).
Apache 2.0 License
"""
import base64
import html
import json
import secrets
import time
from urllib.parse import urlencode

import jwt
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI, Form, Query
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

app = FastAPI(title="KU Student Mock Auth Server")

KEY_PATH = Path(__file__).resolve().parent / "auth_key.pem"
if KEY_PATH.exists():
    _priv = serialization.load_pem_private_key(KEY_PATH.read_bytes(), password=None)
else:
    _priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    KEY_PATH.write_bytes(
        _priv.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
_pub = _priv.public_key().public_numbers()
KID = "ku-auth-key-1"
ISSUER = "http://ku-auth:8088"

AUTH_CODES: dict[str, dict] = {}

SCOPE_LABELS = {
    "ku_student_id_vc_ldp": ("Student ID card", "विद्यार्थी परिचयपत्र"),
    "ku_student_health_vc_ldp": ("Health card", "स्वास्थ्य कार्ड"),
    "ku_student_fitness_vc_ldp": ("Fitness credential", "खेलकुद योग्यता प्रमाणपत्र"),
}
CLIENT_LABELS = {
    "wallet-demo": "MOSIP Inji Web wallet",
    "ku-student-wallet": "KU student wallet",
}


def _b64u(n: int, length: int | None = None) -> str:
    b = n.to_bytes(length or (n.bit_length() + 7) // 8, "big")
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


@app.get("/health")
def health():
    return {"status": "UP"}


@app.get("/.well-known/jwks.json")
def jwks():
    return {
        "keys": [
            {
                "kty": "RSA",
                "kid": KID,
                "use": "sig",
                "alg": "RS256",
                "n": _b64u(_pub.n),
                "e": _b64u(_pub.e),
            }
        ]
    }


@app.get("/.well-known/oauth-authorization-server")
def metadata():
    return {
        "issuer": ISSUER,
        # The browser opens authorization_endpoint, so it is the host-published address.
        # Only servers (Mimoto) call token_endpoint, so it is the internal Docker name.
        "authorization_endpoint": "http://localhost:8088/authorize",
        "token_endpoint": f"{ISSUER}/oauth/token",
        "jwks_uri": f"{ISSUER}/.well-known/jwks.json",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "client_credentials"],
        "code_challenge_methods_supported": ["S256"],
    }


@app.get("/authorize", response_class=HTMLResponse)
def authorize_page(
    client_id: str = Query("wallet-demo"),
    redirect_uri: str = Query("http://localhost:3004"),
    scope: str = Query("ku_student_id_vc_ldp"),
    state: str = Query(""),
):
    e = html.escape
    wanted = SCOPE_LABELS.get(scope, (scope, scope))
    app_name = CLIENT_LABELS.get(client_id, client_id)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kathmandu University sign-in</title>
<style>
:root{{--navy:#0b3d6e;--gold:#c9a227;--ink:#14202e;--muted:#5b6b7d;--line:#dde4ec}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:"Segoe UI",system-ui,sans-serif;background:#f4f7fb;color:var(--ink)}}
header{{background:var(--navy);color:#fff;border-bottom:3px solid var(--gold);padding:14px 20px}}
header b{{font-size:17px}} header small{{display:block;opacity:.8;font-size:12px}}
main{{max-width:430px;margin:40px auto;padding:0 16px}}
.card{{background:#fff;border:1px solid var(--line);border-radius:14px;padding:24px;box-shadow:0 4px 16px rgba(16,24,40,.06)}}
h1{{font-size:21px;margin:0 0 4px}} .ne{{color:var(--muted);font-family:"Noto Sans Devanagari","Nirmala UI",sans-serif}}
.ask{{background:#eaf2fb;border-radius:10px;padding:12px 14px;margin:16px 0;font-size:14px}}
label{{display:block;font-size:13px;color:var(--muted);margin:14px 0 6px}}
input{{width:100%;padding:11px 12px;border:1px solid var(--line);border-radius:8px;font:inherit}}
button{{width:100%;margin-top:16px;padding:11px;border:0;border-radius:8px;background:var(--navy);color:#fff;font:inherit;font-weight:600;cursor:pointer}}
button:focus-visible,input:focus-visible{{outline:3px solid var(--gold);outline-offset:2px}}
.fine{{font-size:12px;color:var(--muted);margin-top:16px}}
</style></head><body>
<header><b>Kathmandu University</b><small>काठमाडौं विश्वविद्यालय · Student sign-in</small></header>
<main><div class="card">
<h1>Sign in to continue</h1><div class="ne">साइन इन गर्नुहोस्</div>
<div class="ask"><b>{e(app_name)}</b> is asking KU to issue your <b>{e(wanted[0])}</b>
<span class="ne">{e(wanted[1])}</span></div>
<form method="post" action="/authorize">
  <input type="hidden" name="redirect_uri" value="{e(redirect_uri)}">
  <input type="hidden" name="scope" value="{e(scope)}">
  <input type="hidden" name="state" value="{e(state)}">
  <label for="sid">Student ID · विद्यार्थी परिचय नं.</label>
  <input id="sid" name="student_id" value="KU-2025-SOE-0016" required autofocus>
  <button type="submit">Sign in and issue · जारी गर्नुहोस्</button>
</form>
<p class="fine">Demo sign-in: any synthetic student ID is accepted without a password. In production this is KU single
sign-on or MOSIP eSignet. Try KU-2020-SOS-0001 (expired) or KU-2023-SOA-0006 (unfit for sports).</p>
</div></main></body></html>"""


@app.post("/authorize")
def authorize_submit(
    student_id: str = Form(...),
    redirect_uri: str = Form(...),
    scope: str = Form("ku_student_id_vc_ldp"),
    state: str = Form(""),
):
    code = secrets.token_urlsafe(24)
    AUTH_CODES[code] = {"sub": student_id.strip(), "scope": scope}
    sep = "&" if "?" in redirect_uri else "?"
    params = urlencode({"code": code, "state": state})
    return RedirectResponse(f"{redirect_uri}{sep}{params}", status_code=302)


@app.post("/oauth/token")
def token(
    grant_type: str = Form("authorization_code"),
    code: str = Form(""),
    student_id: str = Form(""),
    scope: str = Form("ku_student_id_vc_ldp"),
):
    if grant_type == "authorization_code":
        entry = AUTH_CODES.pop(code, None)
        if not entry:
            return JSONResponse({"error": "invalid_grant"}, status_code=400)
        sub = entry["sub"]
        tok_scope = entry["scope"]
    else:
        if not student_id:
            return JSONResponse({"error": "invalid_request", "error_description": "student_id required"}, status_code=400)
        sub = student_id.strip()
        tok_scope = scope

    now = int(time.time())
    access_token = jwt.encode(
        {
            "iss": ISSUER,
            "sub": sub,
            "aud": "http://certify-nginx:80/v1/certify/issuance/credential",
            "client_id": "wallet-demo",
            "scope": tok_scope,
            "iat": now,
            "exp": now + 3600,
        },
        _priv,
        algorithm="RS256",
        headers={"kid": KID},
    )
    return {"access_token": access_token, "token_type": "Bearer", "expires_in": 3600, "scope": tok_scope}
