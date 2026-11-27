# Extending KU-VC with Python

KU-VC is built so that **new use cases are Python, not Java**. MOSIP Inji does the cryptography and the standards
(OpenID4VCI, W3C VC 2.0, Bitstring Status List). Everything KU-specific is small Python modules on top.

```mermaid
flowchart LR
    subgraph Effort["How much work is a new feature?"]
        direction TB
        E1["🟢 New verifier desk<br/>1 Python file · ~25 lines<br/>no restart of Inji"]
        E2["🟢 New business rule<br/>1 Python function"]
        E3["🟢 New script / report / bulk job<br/>uses the kuvc library or portal API"]
        E4["🟡 New portal page or API<br/>FastAPI route + Jinja template"]
        E5["🟠 New credential type<br/>SQL + Velocity template + JSON-LD context<br/>+ 1 registry entry"]
    end
```

| Recipe | You touch | Restart | Time |
|---|---|---|---|
| [1. Add a verifier desk](#1-add-a-verifier-desk-one-file) | `verifier-pages/policies/<name>.py` | `ku-verifier-pages` | minutes |
| [2. Add a business rule](#2-add-a-business-rule) | the policy file | `ku-verifier-pages` | minutes |
| [3. Write a script with `kuvc`](#3-write-a-script-or-cli-command-with-kuvc) | `scripts/*.py` | none | minutes |
| [4. Add a portal feature](#4-add-a-page-or-api-to-the-admin-portal) | `admin-portal/app.py` + template | `ku-admin-portal` | an hour |
| [5. Add a credential type](#5-add-a-new-credential-type) | SQL, `build_certify_sql.py`, context JSON, `kuvc/credentials.py` | `ku-certify` | half a day |

> **Live-demo tip.** Recipe 1 is the best moment in the presentation. Copy
> [`docs/examples/hospital_internship.py`](examples/hospital_internship.py) into `verifier-pages/policies/`, run
> `docker restart ku-verifier-pages`, refresh http://localhost:8502, and a new hospital desk with a custom rule appears.

---

## How the pieces fit

```mermaid
flowchart TB
    subgraph You["What you write"]
        POL["policies/my_desk.py<br/>POLICY = VerifierPolicy(...)"]
        SCR["scripts/my_job.py"]
        RT["@app.get('/my-page')"]
    end
    subgraph Framework["What already exists"]
        DISC["policies.discover()<br/>auto-registers every POLICY"]
        EVAL["verifier-pages: evaluate()<br/>decode → Inji Verify → type → rules → disclose → log"]
        KUVC["kuvc library<br/>issue · verify · revoke · qr · db"]
        API["Admin Portal JSON API<br/>/api/issue · /api/students · /api/metrics<br/>/api/credentials/{id}/revoke"]
    end
    POL --> DISC --> EVAL --> KUVC
    SCR --> KUVC
    SCR --> API
    RT --> KUVC
```

---

## 1. Add a verifier desk (one file)

Every module in [`verifier-pages/policies/`](../verifier-pages/policies/) that defines `POLICY` becomes a page at
`/verify/<id>`, a tile on the verifier home page, and a JSON endpoint at `/api/verify/<id>`. No registration code is
needed.

```python
# verifier-pages/policies/hostel_gate.py
from . import VerifierPolicy

POLICY = VerifierPolicy(
    id="hostel-gate",                                   # URL: /verify/hostel-gate
    title_en="Hostel Gate", title_ne="छात्रावास गेट",
    purpose_en="Let enrolled students into the hostel.",
    purpose_ne="भर्ना भएका विद्यार्थीलाई छात्रावासमा प्रवेश दिने।",
    accepts=("KUStudentIDCredential",),                 # which credential types are acceptable
    disclose={"KUStudentIDCredential": ("photo", "full_name")},   # the ONLY claims shown to the guard
    rule_descriptions=(("Student ID must be valid, unexpired and not revoked",
                        "विद्यार्थी परिचयपत्र मान्य, म्याद ननाघेको र रद्द नगरिएको हुनुपर्छ"),),
    accent="#4a5d23",
    order=40,
)
```

```bash
docker restart ku-verifier-pages        # source is bind-mounted, so no image rebuild
```

What you get for free: a **wallet request** (OpenID4VP: the desk asks, the student's wallet signs a presentation,
holder binding checked); camera, QR-image and paste input; PixelPass decoding; the Inji Verify signature, expiry and
revocation check; the credential-type check; a bilingual result card; anonymous `verify_logs` metrics in the verifier's
own database; and JSON APIs for automated tests (`/api/verify/<id>` and `/api/verify/<id>/request`).

### Asking for several credentials at once

By default a wallet request asks for any one of `accepts`. To require a combination, add `presentation`: a tuple of
alternatives, each a set of credential types that must all be presented, signed by the same wallet key:

```python
    accepts=("KUStudentHealthCredential",),                                 # what the Scan QR tabs accept
    disclose={"KUStudentHealthCredential": ("blood_group", "allergies"),
              "KUStudentIDCredential": ("photo", "full_name")},
    presentation=(("KUStudentIDCredential", "KUStudentHealthCredential"),), # wallet request: ID AND health card
```

The fields in `disclose` are sent with the request, so the student's wallet shows exactly what the desk will display
before they tap **Share**. The desk also checks that every presented credential names the same student. See
[`clinic.py`](../verifier-pages/policies/clinic.py).

Worked examples in the repo:
- [`sports_meet.py`](../verifier-pages/policies/sports_meet.py): accepts two credential types and adds a rule (live).
- [`docs/examples/hospital_internship.py`](examples/hospital_internship.py): custom rule function (copy in to activate).

---

## 2. Add a business rule

A rule is any Python callable that takes the `credentialSubject` dict and returns `None` to pass, or a
`(english, nepali)` message to fail. Rules run **only after** Inji Verify has confirmed the signature, so they operate
on data KU really signed.

```python
from datetime import date
from . import VerifierPolicy, require_claim_equals

def enrolled_at_least_two_years(subject):
    year = int(subject.get("enrolment_year", 9999))
    if date.today().year - year >= 2:
        return None
    return ("Requires at least two years of enrolment", "कम्तीमा दुई वर्षको भर्ना आवश्यक")

POLICY = VerifierPolicy(
    ...,
    rules=(
        enrolled_at_least_two_years,                                   # custom function
        require_claim_equals("fitness_for_sports", "fit",              # reusable factory
                             "Not certified fit", "योग्य प्रमाणित छैन"),
    ),
)
```

```mermaid
flowchart LR
    A[Inji Verify: SUCCESS] --> B{type in accepts?}
    B -- yes --> C[rule 1] --> D[rule 2] --> E[✓ accepted]
    B -- no --> X[✕ WRONG_TYPE]
    C -- fail --> Y[✕ POLICY_FAILED + message]
    D -- fail --> Y
```

Test it like any Python function, then end to end through the API:

```python
def test_hostel_gate_accepts_student(id_vc):
    assert present("hostel-gate", id_vc)["accepted"]
```

---

## 3. Write a script or CLI command with `kuvc`

The [`kuvc`](../kuvc/) package wraps every Inji call. From the host (WSL) it talks to the published ports:

```python
from kuvc.issuer import issue_credential
from kuvc.verifier import verify_credential
from kuvc.revocation import set_revoked
from kuvc import qr

vc = issue_credential("KU-2025-SOE-0016", "health")      # OpenID4VCI against Inji Certify
print(verify_credential(vc).status)                       # SUCCESS
open("card.png", "wb").write(qr.png(vc))                  # PixelPass QR
set_revoked(vc)                                            # REVOKED within ~1 minute
```

The same functions are available as a CLI:

```bash
.venv/bin/python -m kuvc issue KU-2025-SOE-0016 --type health -o card.json
.venv/bin/python -m kuvc verify card.json         # SUCCESS  Valid / मान्य  (550 ms)
.venv/bin/python -m kuvc qr card.json -o card.png
.venv/bin/python -m kuvc revoke card.json
```

Worked examples:
- [`scripts/bulk_issue.py`](../scripts/bulk_issue.py): issue for a whole school (start of semester). About 40 lines.
- [`scripts/prepare_demo.py`](../scripts/prepare_demo.py): issues, verifies and revokes a realistic set for presentations.

Ideas that follow the same pattern: an end-of-semester job that revokes graduates' ID cards, a nightly CSV export of
`/api/metrics` for the proposal, or an SMS/email notification hook after revocation.

---

## 4. Add a page or API to the Admin Portal

[`admin-portal/app.py`](../admin-portal/app.py) is plain FastAPI. Database access uses the SQLAlchemy models in
[`kuvc/db.py`](../kuvc/db.py).

```python
# admin-portal/app.py
@app.get("/api/metrics/by-school")
def metrics_by_school():
    """Issued credentials per school — e.g. for a proposal chart."""
    with session() as s:
        rows = s.execute(
            select(Student.school, func.count(IssuedCredential.id))
            .join(IssuedCredential, IssuedCredential.student_id == Student.student_id)
            .group_by(Student.school)).all()
    return {school: n for school, n in rows}
```

For an HTML page, add a Jinja template in `admin-portal/templates/` extending `base.html`, and draw charts with the
helpers in [`admin-portal/charts.py`](../admin-portal/charts.py) (server-side SVG, no JS library). Then run
`docker restart ku-admin-portal`.

> Keep the Admin Portal on `127.0.0.1`. It has no login by design (single-operator POC); see
> [SECURITY_PRIVACY.md](../SECURITY_PRIVACY.md) before adding anything that changes data.

---

## 5. Add a new credential type

Example: a **KU Scholarship Credential** (`KUScholarshipCredential`). This is the only recipe that touches Inji
configuration, but it is still configuration plus Python, with no Java.

```mermaid
flowchart LR
    S1["1 · SQL table<br/>infra/config/ku_tables.sql"] --> S2["2 · Scope → SQL query<br/>certify-postgres-ku.properties"]
    S2 --> S3["3 · Velocity template + display<br/>infra/build_certify_sql.py"]
    S3 --> S4["4 · JSON-LD context<br/>credential-templates/ → GitHub Pages"]
    S4 --> S5["5 · Python registry<br/>kuvc/credentials.py"]
    S5 --> S6["6 · Verifier policy<br/>verifier-pages/policies/"]
    S6 --> S7["7 · Test<br/>tests/test_e2e.py"]
```

1. **Data.** Add `certify.ku_scholarships (student_id PK/FK, scheme, amount_npr, academic_year)` to
   `infra/config/ku_tables.sql`, then run `infra/seed_ku_tables.sh` (or apply the DDL).
2. **Query.** Add a scope to `mosip.certify.data-provider-plugin.postgres.scope-query-mapping` in
   `infra/config/certify-postgres-ku.properties`:
   `'ku_scholarship_vc_ldp': 'SELECT s.student_id, s.full_name, k.scheme, CAST(k.amount_npr AS VARCHAR) AS amount_npr FROM certify.ku_students s JOIN certify.ku_scholarships k ON k.student_id = s.student_id WHERE s.student_id = :id AND s.is_active'`
   Rules: no single quotes inside the SQL (SpEL map literal) and no `::` casts (use `CAST(… AS VARCHAR)`).
3. **Template.** In `infra/build_certify_sql.py`, add a template dict (context `VC_CONTEXT` first, `validFrom`/`validUntil`,
   `${column}` placeholders) and a `make_insert(...)` call with bilingual display names. Run it, then apply the new
   `INSERT` to the live DB (or add it to the generated migration).
4. **Vocabulary.** Create `credential-templates/ku-scholarship-context.json` (copy an existing one), publish it to
   GitHub Pages under `/contexts/`, and check it returns HTTP 200. Inji Verify fetches it at verification time.
5. **Registry.** Add a `CredentialType(...)` entry and claim labels to [`kuvc/credentials.py`](../kuvc/credentials.py).
   The Admin Portal shows a new "Issue" button automatically.
6. **Verifier.** Add a policy (recipe 1) that `accepts=("KUScholarshipCredential",)`.
7. **Restart and test.** `infra/start.sh`, then add a parametrised case to `test_issue_and_verify_each_type`.

---

## Development loop

```bash
cd ~/ku-vc
# edit Python / templates …
docker restart ku-admin-portal ku-verifier-pages    # pick up code changes (bind-mounted)
infra/smoke_test.sh                                 # every demo URL returns 200
.venv/bin/pytest -m "not slow" -q                   # ~30 s
.venv/bin/pytest -q                                 # full suite incl. revocation (~1.5 min)
```

If a config file mounted as a single file (`infra/config/*.properties`, `*.sql`) is edited, run `infra/start.sh`
(it uses `--force-recreate`). Docker Desktop cannot follow a file that was replaced with a new inode.
