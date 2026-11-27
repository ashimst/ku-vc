"""KU-VC Admin Portal — issuer-side back office for the POC.

SECURITY: bound to 127.0.0.1 only (see docker-compose.yml) and must NEVER be exposed
through Cloudflare Tunnel. It has no login because it is a single-operator local demo.

Features
  * Dashboard: KPIs + charts from Inji Certify's ledger, the KU tables, and the verifier's
    anonymous statistics (fetched over HTTP; the verifier has its own database)
  * Students: list / search / create / edit / activate-deactivate (+ health card)
  * Issue any of the three credential types (OpenID4VCI via Inji Certify)
  * Demo wallet card: PixelPass QR, JSON download, one-click "Present to <verifier>"
  * Issued credentials from Inji Certify's ledger (every channel: portal, student wallet, Inji Web)
  * Revoke via Inji Certify's Bitstring Status List API

Run (in Docker): uvicorn --app-dir /app/admin-portal app:app --port 8501
Apache 2.0 License. SYNTHETIC DATA ONLY.
"""
import base64
import hashlib
import hmac
import io
import json
import os
import secrets
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from PIL import Image, ImageDraw
from pydantic import BaseModel
import requests
from sqlalchemy import Integer, func, or_, select

import charts
import kuvc
from kuvc import config, qr
from kuvc.credentials import CREDENTIAL_TYPES, get_type, label
from kuvc.db import HealthCard, IssuedCredential, LedgerEntry, Setting, StatusTransaction, Student, session
from kuvc.issuer import IssuanceError, issue_credential
from kuvc.revocation import RevocationError, set_revoked, set_slot_revoked, status_entry

HERE = Path(__file__).resolve().parent
KUVC_STATIC = Path(kuvc.__file__).resolve().parent / "static"

app = FastAPI(title="KU-VC Admin Portal", version=kuvc.__version__)
app.mount("/static/ku", StaticFiles(directory=KUVC_STATIC), name="ku-static")
templates = Jinja2Templates(directory=HERE / "templates")
templates.env.globals.update(CREDENTIAL_TYPES=CREDENTIAL_TYPES, label=label, config=config,
                             today=date.today, asset_v=f"{kuvc.__version__}-{int(datetime.now().timestamp())}")

ADMIN_USER = os.environ.get("KU_ADMIN_USER", "admin")
ADMIN_PASSWORD = os.environ.get("KU_ADMIN_PASSWORD", "ku-admin-2026")
_SESSION_SECRET = os.environ.get("KU_ADMIN_SESSION_SECRET", secrets.token_hex(32)).encode("utf-8")
SESSION_COOKIE = "ku_admin_session"


def _sign_session(user: str) -> str:
    exp = int(datetime.now(timezone.utc).timestamp()) + 8 * 3600
    payload = f"{user}:{exp}"
    sig = hmac.new(_SESSION_SECRET, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}:{sig}"


def _verify_session(token: str | None) -> str | None:
    if not token:
        return None
    parts = token.split(":")
    if len(parts) != 3:
        return None
    user, exp_s, sig = parts
    try:
        if int(exp_s) < int(datetime.now(timezone.utc).timestamp()):
            return None
    except ValueError:
        return None
    expected = hmac.new(_SESSION_SECRET, f"{user}:{exp_s}".encode("utf-8"), hashlib.sha256).hexdigest()
    return user if hmac.compare_digest(sig, expected) else None


@app.middleware("http")
async def require_admin_session(request: Request, call_next):
    path = request.url.path
    if path in ("/health", "/login") or path.startswith("/static/"):
        request.state.admin_user = _verify_session(request.cookies.get(SESSION_COOKIE))
        return await call_next(request)
    user = _verify_session(request.cookies.get(SESSION_COOKIE))
    if not user and request.headers.get("X-Admin-Key") == ADMIN_PASSWORD:
        user = ADMIN_USER
    if not user:
        if path.startswith("/api/"):
            return JSONResponse({"detail": "Authentication required"}, status_code=401)
        return RedirectResponse(f"/login?next={path}", status_code=302)
    request.state.admin_user = user
    return await call_next(request)


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, next: str = "/"):
    return templates.TemplateResponse(request, "login.html", {"nav": "", "next_url": next, "error": ""})


@app.post("/login")
def login_submit(request: Request, username: str = Form(...), password: str = Form(...), next: str = Form("/")):
    if secrets.compare_digest(username.strip(), ADMIN_USER) and secrets.compare_digest(password, ADMIN_PASSWORD):
        target = next if next.startswith("/") else "/"
        resp = RedirectResponse(target, status_code=302)
        resp.set_cookie(SESSION_COOKIE, _sign_session(ADMIN_USER), httponly=True, samesite="lax", max_age=8 * 3600)
        return resp
    return templates.TemplateResponse(
        request, "login.html",
        {"nav": "", "next_url": next, "error": "Invalid username or password."},
        status_code=401,
    )


@app.post("/logout")
def logout():
    resp = RedirectResponse("/login", status_code=302)
    resp.delete_cookie(SESSION_COOKIE)
    return resp

SCHOOLS = {
    "School of Science": "SOS", "School of Engineering": "SOE", "School of Management": "SOM",
    "School of Medical Sciences": "SOMED", "School of Education": "SOED", "School of Arts": "SOA",
    "School of Law": "SOL",
}
# Fallback if the verifier's public desk directory (/api/desks) is unreachable.
VERIFIERS = [("library", "Library & Exam Hall"), ("clinic", "Campus Clinic"),
             ("employer", "Internship Employer"), ("sports-meet", "Sports Meet (extension)")]


def verifier_desks() -> list[tuple[str, str]]:
    try:
        r = requests.get(f"{config.VERIFIER_INTERNAL_URL}/api/desks", timeout=5)
        r.raise_for_status()
        return [(d["id"], d["title_en"]) for d in r.json()]
    except requests.RequestException:
        return VERIFIERS


def verifier_stats() -> dict | None:
    """Anonymous totals published by the verifier service. None if it is unreachable."""
    try:
        r = requests.get(f"{config.VERIFIER_INTERNAL_URL}/api/stats", timeout=5)
        r.raise_for_status()
        return r.json()
    except requests.RequestException:
        return None


# --------------------------------------------------------------------------- Inji Certify ledger
def activity_since(s) -> datetime | None:
    """Demo 'activity since' marker set by /api/demo/reset (naive UTC, like Certify's ledger)."""
    row = s.get(Setting, "activity_since")
    return datetime.fromisoformat(row.value) if row else None


def slot_states(s, slots: set[tuple[str, int]]) -> dict[tuple[str, int], StatusTransaction]:
    """Latest status transaction per status-list slot."""
    if not slots:
        return {}
    idx = {i for _, i in slots}
    q = (select(StatusTransaction).where(StatusTransaction.status_purpose == "revocation",
                                         StatusTransaction.status_list_index.in_(idx))
         .order_by(StatusTransaction.cr_dtimes))
    latest = {}
    for t in s.scalars(q):
        latest[(t.status_list_credential_id, int(t.status_list_index))] = t
    return {k: v for k, v in latest.items() if k in slots}


def ledger_rows(s, student_id: str | None = None, all_time: bool = False, limit: int = 300) -> list[dict]:
    """Every credential Inji Certify issued, newest first, with revocation state and channel."""
    q = select(LedgerEntry).order_by(LedgerEntry.issuance_date.desc()).limit(limit)
    since = None if all_time else activity_since(s)
    if since:
        q = q.where(LedgerEntry.issuance_date >= since)
    if student_id:
        q = q.where(LedgerEntry.indexed_attributes["student_id"].astext == student_id)
    entries = s.scalars(q).all()
    copies = dict(s.execute(select(IssuedCredential.credential_id, IssuedCredential.id)
                            .where(IssuedCredential.credential_id.in_([e.credential_id for e in entries]))).all())
    states = slot_states(s, {e.status_slot for e in entries if e.status_slot})
    names = dict(s.execute(select(Student.student_id, Student.full_name)
                           .where(Student.student_id.in_({e.student_id for e in entries}))).all())
    rows = []
    for e in entries:
        t = states.get(e.status_slot) if e.status_slot else None
        rows.append({"lid": e.id, "credential_id": e.credential_id, "student_id": e.student_id,
                     "name": names.get(e.student_id, ""), "type": e.ku_type, "issued": e.issuance_date,
                     "expires": e.expiration_date, "slot": e.status_slot,
                     "revoked": bool(t and t.status_value), "pending": bool(t and not t.is_processed),
                     "revoked_at": t.cr_dtimes if t and t.status_value else None,
                     "portal_id": copies.get(e.credential_id)})
    return rows


def avatar_data_uri(student_id: str, name: str) -> str:
    """Same deterministic geometric avatar as data-generator/generate_ku_data.py."""
    d = hashlib.sha256(student_id.encode()).digest()
    bg, fg = (40 + d[0] % 140, 40 + d[1] % 140, 40 + d[2] % 140), (240, 240, 245)
    img = Image.new("RGB", (96, 96), bg)
    draw = ImageDraw.Draw(img)
    draw.ellipse([16, 16, 80, 80], outline=fg, width=3)
    draw.rectangle([32, 36, 64, 60], outline=fg, width=2)
    initials = "".join(p[0] for p in name.split()[:2]).upper()
    draw.text((38, 42), initials, fill=fg)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def redirect(url: str, msg: str = "", kind: str = "ok") -> RedirectResponse:
    sep = "&" if "?" in url else "?"
    return RedirectResponse(f"{url}{sep}msg={msg}&kind={kind}" if msg else url, status_code=303)


def render(request: Request, name: str, **ctx):
    ctx.setdefault("flash", (request.query_params.get("msg"), request.query_params.get("kind", "ok")))
    return templates.TemplateResponse(request, name, ctx)


# --------------------------------------------------------------------------- dashboard
def metrics() -> dict:
    with session() as s:
        students = s.scalar(select(func.count()).select_from(Student))
        active = s.scalar(select(func.count()).select_from(Student).where(Student.is_active))
        expired = s.scalar(select(func.count()).select_from(Student).where(Student.valid_until < date.today()))
        per_school = s.execute(select(Student.school, func.count()).group_by(Student.school)
                               .order_by(func.count().desc())).all()
        issued_rows = ledger_rows(s, limit=100000)
        since = activity_since(s)
    issued = len(issued_rows)
    revoked = sum(1 for r in issued_rows if r["revoked"])
    by_type: dict[str, int] = defaultdict(int)
    for r in issued_rows:
        by_type[r["type"]] += 1

    vs = verifier_stats()
    pages: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    table = []
    total_v, total_ok, wsum = 0, 0, 0.0
    for row in (vs or {}).get("by_page_result", []):
        page, result, n, avg_ms = row["page"], row["result"], row["count"], float(row["avg_ms"] or 0)
        pages[page][charts.status_role(result)] += n
        table.append({"page": page, "result": result, "count": n, "avg_ms": round(avg_ms)})
        total_v += n
        total_ok += n if result == "SUCCESS" else 0
        wsum += avg_ms * n
    day_counts = {d["date"]: d["count"] for d in (vs or {}).get("per_day", [])}
    days = [(date.today() - timedelta(days=i)) for i in range(6, -1, -1)]
    recent = [{**r, "timestamp": datetime.fromisoformat(r["timestamp"])} for r in (vs or {}).get("recent", [])]
    return {
        "students": students, "active": active, "expired": expired, "issued": issued, "revoked": revoked,
        "since": since, "verifier_up": vs is not None,
        "verifications": total_v, "accept_rate": round(100 * total_ok / total_v) if total_v else None,
        "avg_ms": round(wsum / total_v) if total_v else None,
        "chart_results": charts.stacked_hbars(sorted(((p, dict(c)) for p, c in pages.items()),
                                                     key=lambda r: -sum(r[1].values()))),
        "chart_days": charts.columns([(d.strftime("%a %d"), day_counts.get(str(d), 0)) for d in days]),
        "chart_schools": charts.hbars([(sch.replace("School of ", ""), n) for sch, n in per_school]),
        "chart_types": charts.hbars([(CREDENTIAL_TYPES[t].label_en, n) for t, n in by_type.items() if t in CREDENTIAL_TYPES]),
        "legend": charts.legend(),
        "result_table": sorted(table, key=lambda r: (r["page"], -r["count"])),
        "by_type": dict(by_type),
        "recent": recent,
    }


@app.get("/health")
def health():
    return {"status": "UP"}


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    return render(request, "dashboard.html", m=metrics(), nav="dash")


@app.get("/api/metrics")
def api_metrics():
    m = metrics()
    return {k: v for k, v in m.items() if not k.startswith("chart") and k not in ("legend", "recent")}


# --------------------------------------------------------------------------- students
@app.get("/students", response_class=HTMLResponse)
def students(request: Request, q: str = "", school: str = "", status: str = ""):
    with session() as s:
        stmt = select(Student).order_by(Student.student_id)
        if q:
            like = f"%{q.strip()}%"
            stmt = stmt.where(or_(Student.student_id.ilike(like), Student.full_name.ilike(like),
                                  Student.programme.ilike(like)))
        if school:
            stmt = stmt.where(Student.school == school)
        if status == "active":
            stmt = stmt.where(Student.is_active, Student.valid_until >= date.today())
        elif status == "expired":
            stmt = stmt.where(Student.valid_until < date.today())
        elif status == "inactive":
            stmt = stmt.where(Student.is_active.is_(False))
        rows = s.scalars(stmt).all()
        counts = dict(s.execute(select(IssuedCredential.student_id, func.count())
                                .group_by(IssuedCredential.student_id)).all())
    ctx = dict(rows=rows, counts=counts, q=q, school=school, status=status, schools=SCHOOLS, nav="students")
    if request.headers.get("HX-Request"):
        return templates.TemplateResponse(request, "_students_table.html", ctx)
    return render(request, "students.html", **ctx)


def _student_or_404(s, sid: str) -> Student:
    st = s.get(Student, sid)
    if not st:
        raise HTTPException(404, f"Student {sid} not found")
    return st


@app.get("/api/students")
def api_students(school: str = "", active_only: bool = True):
    """Minimal JSON list for scripts (e.g. scripts/bulk_issue.py). No photos, no health data."""
    with session() as s:
        stmt = select(Student.student_id, Student.full_name, Student.school, Student.valid_until, Student.is_active)
        if school:
            stmt = stmt.where(Student.school == school)
        if active_only:
            stmt = stmt.where(Student.is_active, Student.valid_until >= date.today())
        rows = s.execute(stmt.order_by(Student.student_id)).all()
    return [{"student_id": r[0], "full_name": r[1], "school": r[2], "valid_until": str(r[3]), "is_active": r[4]}
            for r in rows]


@app.get("/students/new", response_class=HTMLResponse)
def student_new(request: Request):
    blank = Student(student_id="", full_name="", gender="Female", school="School of Engineering",
                    programme="", enrolment_year=date.today().year,
                    valid_until=date(date.today().year + 4, 8, 31), date_of_birth=date(2006, 1, 1))
    h = HealthCard(blood_group="O+", fitness_for_sports="fit", issuing_clinic="KU Health Clinic (synthetic)")
    return render(request, "student_form.html", st=blank, h=h, is_new=True, schools=SCHOOLS, nav="students")


@app.post("/students/new")
def student_create(full_name: str = Form(...), date_of_birth: date = Form(...), gender: str = Form(...),
                   school: str = Form(...), programme: str = Form(...), enrolment_year: int = Form(...),
                   valid_until: date = Form(...), blood_group: str = Form(""), allergies: str = Form(""),
                   vaccinations: str = Form(""), fitness_for_sports: str = Form("fit"),
                   last_checkup_date: str = Form(""), issuing_clinic: str = Form("")):
    code = SCHOOLS.get(school, "SOS")
    with session() as s:
        seq = (s.scalar(select(func.max(func.cast(func.right(Student.student_id, 4), Integer)))) or 0) + 1
        sid = f"KU-{enrolment_year}-{code}-{seq:04d}"
        st = Student(student_id=sid, full_name=full_name.strip(), date_of_birth=date_of_birth, gender=gender,
                     school=school, programme=programme.strip(), enrolment_year=enrolment_year,
                     valid_until=valid_until, photo=avatar_data_uri(sid, full_name), is_active=True)
        st.health = HealthCard(blood_group=blood_group, allergies=allergies, vaccinations=vaccinations,
                               fitness_for_sports=fitness_for_sports, issuing_clinic=issuing_clinic,
                               last_checkup_date=date.fromisoformat(last_checkup_date) if last_checkup_date else None)
        s.add(st)
    return redirect(f"/students/{sid}", f"Created synthetic student {sid}")


@app.get("/students/{sid}", response_class=HTMLResponse)
def student_detail(request: Request, sid: str):
    with session() as s:
        st = _student_or_404(s, sid)
        _ = st.health
        issued = ledger_rows(s, student_id=sid, all_time=True, limit=50)
    return render(request, "student_detail.html", st=st, issued=issued, nav="students")


@app.get("/students/{sid}/edit", response_class=HTMLResponse)
def student_edit(request: Request, sid: str):
    with session() as s:
        st = _student_or_404(s, sid)
        h = st.health
    h = h or HealthCard(fitness_for_sports="fit")   # transient, never added to a session
    return render(request, "student_form.html", st=st, h=h, is_new=False, schools=SCHOOLS, nav="students")


@app.post("/students/{sid}/edit")
def student_update(sid: str, full_name: str = Form(...), date_of_birth: date = Form(...), gender: str = Form(...),
                   school: str = Form(...), programme: str = Form(...), enrolment_year: int = Form(...),
                   valid_until: date = Form(...), blood_group: str = Form(""), allergies: str = Form(""),
                   vaccinations: str = Form(""), fitness_for_sports: str = Form("fit"),
                   last_checkup_date: str = Form(""), issuing_clinic: str = Form("")):
    now = datetime.now(timezone.utc)
    with session() as s:
        st = _student_or_404(s, sid)
        st.full_name, st.date_of_birth, st.gender = full_name.strip(), date_of_birth, gender
        st.school, st.programme, st.enrolment_year = school, programme.strip(), enrolment_year
        st.valid_until, st.upd_dtimes = valid_until, now
        h = st.health or HealthCard(student_id=sid)
        h.blood_group, h.allergies, h.vaccinations = blood_group, allergies, vaccinations
        h.fitness_for_sports, h.issuing_clinic, h.upd_dtimes = fitness_for_sports, issuing_clinic, now
        h.last_checkup_date = date.fromisoformat(last_checkup_date) if last_checkup_date else None
        st.health = h
    return redirect(f"/students/{sid}", "Saved. Already-issued credentials keep the old values — "
                                        "issue new ones (and revoke the old) to apply changes.", "info")


@app.post("/students/{sid}/toggle-active")
def student_toggle(sid: str):
    with session() as s:
        st = _student_or_404(s, sid)
        st.is_active = not st.is_active
        state = "re-activated" if st.is_active else "deactivated — Inji Certify will refuse new credentials"
    return redirect(f"/students/{sid}", f"Student {state}.", "info")


# --------------------------------------------------------------------------- issuance
def _store(sid: str, vc: dict) -> int:
    cs = status_entry(vc) or {}
    with session() as s:
        row = IssuedCredential(credential_id=vc.get("id", ""), student_id=sid,
                               credential_type=next(t for t in vc["type"] if t != "VerifiableCredential"),
                               status_list_credential=cs.get("statusListCredential"),
                               status_list_index=int(cs["statusListIndex"]) if cs.get("statusListIndex") else None,
                               valid_until=vc.get("validUntil"), vc_json=vc)
        s.add(row)
        s.flush()
        return row.id


@app.post("/students/{sid}/issue/{ctype}")
def issue(sid: str, ctype: str):
    try:
        vc = issue_credential(sid, ctype)
    except (IssuanceError, KeyError) as e:
        return redirect(f"/students/{sid}", str(e), "bad")
    cid = _store(sid, vc)
    return redirect(f"/credentials/{cid}", f"{get_type(ctype).label_en} issued and signed by Inji Certify.")


class IssueRequest(BaseModel):
    student_id: str
    type: str = "id"


@app.post("/api/issue")
def api_issue(body: IssueRequest):
    try:
        vc = issue_credential(body.student_id, body.type)
    except (IssuanceError, KeyError) as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    return {"id": _store(body.student_id, vc), "credential": vc}


# --------------------------------------------------------------------------- credentials
@app.get("/credentials", response_class=HTMLResponse)
def credentials(request: Request, all: bool = False):
    with session() as s:
        rows = ledger_rows(s, all_time=all)
        since = activity_since(s)
    return render(request, "credentials.html", rows=rows, since=since, all_time=all, nav="creds")


def _ledger_or_404(s, lid: int) -> LedgerEntry:
    e = s.get(LedgerEntry, lid)
    if not e:
        raise HTTPException(404, "No such entry in Inji Certify's ledger")
    return e


@app.get("/issued/{lid}", response_class=HTMLResponse)
def issued_detail(request: Request, lid: int):
    """A credential KU issued but holds no copy of (student wallet, Inji Web): ledger data only."""
    with session() as s:
        e = _ledger_or_404(s, lid)
        row = next(r for r in ledger_rows(s, student_id=e.student_id, all_time=True, limit=100000) if r["lid"] == lid)
    if row["portal_id"]:
        return RedirectResponse(f"/credentials/{row['portal_id']}", status_code=303)
    return render(request, "issued.html", r=row, e=e, nav="creds")


@app.post("/issued/{lid}/revoke")
def issued_revoke(lid: int):
    with session() as s:
        e = _ledger_or_404(s, lid)
        slot = e.status_slot
    if not slot:
        return redirect(f"/issued/{lid}", "This credential has no revocation slot.", "bad")
    try:
        set_slot_revoked(slot[0], slot[1], True)
    except RevocationError as err:
        return redirect(f"/issued/{lid}", str(err), "bad")
    return redirect(f"/issued/{lid}", "Revoked. Inji Certify publishes the updated status list within ~1 minute; "
                                      "after that every verifier, and the student's wallet, sees REVOKED.", "info")


@app.post("/api/issued/{lid}/revoke")
def api_issued_revoke(lid: int):
    with session() as s:
        slot = _ledger_or_404(s, lid).status_slot
    try:
        set_slot_revoked(slot[0], slot[1], True)
    except (RevocationError, TypeError) as err:
        return JSONResponse({"error": str(err)}, status_code=400)
    return {"ledger_id": lid, "revoked": True}


@app.get("/api/issued")
def api_issued(student_id: str = "", all: bool = True):
    with session() as s:
        rows = ledger_rows(s, student_id=student_id or None, all_time=all, limit=500)
    return [{**r, "issued": r["issued"].isoformat(), "expires": r["expires"].isoformat() if r["expires"] else None,
             "revoked_at": r["revoked_at"].isoformat() if r["revoked_at"] else None} for r in rows]


def _cred_or_404(s, cid: int) -> IssuedCredential:
    c = s.get(IssuedCredential, cid)
    if not c:
        raise HTTPException(404, "Credential not found")
    return c


@app.get("/credentials/{cid}", response_class=HTMLResponse)
def credential_detail(request: Request, cid: int):
    with session() as s:
        c = _cred_or_404(s, cid)
        st = c.student
    vc = c.vc_json
    return render(request, "credential.html", c=c, st=st, vc=vc, ctype=CREDENTIAL_TYPES[c.credential_type],
                  qr_svg=qr.svg(vc), qr_text=qr.encode(vc), verifiers=verifier_desks(),
                  vc_pretty=json.dumps(vc, indent=2, ensure_ascii=False), nav="creds")


@app.get("/credentials/{cid}/download")
def credential_download(cid: int):
    with session() as s:
        c = _cred_or_404(s, cid)
    fname = f"{c.student_id}_{CREDENTIAL_TYPES[c.credential_type].short}_{cid}.json"
    return Response(json.dumps(c.vc_json, indent=2, ensure_ascii=False), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{fname}"'})


@app.get("/credentials/{cid}/qr.png")
def credential_qr(cid: int):
    with session() as s:
        c = _cred_or_404(s, cid)
    return Response(qr.png(c.vc_json), media_type="image/png",
                    headers={"Content-Disposition": f'inline; filename="{c.student_id}_{cid}_qr.png"'})


def _revoke(cid: int, reason: str) -> IssuedCredential:
    with session() as s:
        c = _cred_or_404(s, cid)
        if c.revoked_at:
            return c
        set_revoked(c.vc_json, True)
        c.revoked_at, c.revoked_reason = datetime.now(timezone.utc), (reason or "Revoked by administrator")[:256]
        return c


@app.post("/credentials/{cid}/revoke")
def credential_revoke(cid: int, reason: str = Form("")):
    try:
        _revoke(cid, reason)
    except RevocationError as e:
        return redirect(f"/credentials/{cid}", str(e), "bad")
    return redirect(f"/credentials/{cid}", "Revoked. Inji Certify publishes the updated status list within "
                                           "~1 minute; after that every verifier sees REVOKED.", "info")


@app.post("/api/demo/reset")
def api_demo_reset():
    """Start a fresh demo: clear the portal's demo-wallet copies and count issuance from now.
    Students are untouched. Inji Certify's ledger and published revocations are not modified, and the
    verifier's log lives in the verifier's own database (scripts/prepare_demo.py clears it there)."""
    from sqlalchemy import text
    now = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    with session() as s:
        s.execute(text("TRUNCATE certify.ku_issued_credentials RESTART IDENTITY"))
        s.merge(Setting(key="activity_since", value=now))
    return {"reset": True, "activity_since": now}


@app.post("/api/credentials/{cid}/revoke")
def api_revoke(cid: int):
    try:
        c = _revoke(cid, "API")
    except RevocationError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    return {"id": cid, "revoked_at": c.revoked_at.isoformat()}
