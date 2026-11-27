# KU-VC: Kathmandu University Verifiable Credentials

**Tamper-proof, privacy-preserving student credentials (ID, health card, fitness) on MOSIP Inji, the open-source
digital public infrastructure stack, extended in Python.**

A zero-budget, local-first proof of concept by the **KU DPI AI Lab**, prepared as evidence for AIT's **AI4DPI** programme
(Track 5: verifiable credential use cases, health focus).

> ⚠️ **Synthetic data only.** All 100 students, IDs (`KU-YYYY-SCHOOL-NNNN`), avatars and clinic records are generated.
> Never load real personal data. · License: [Apache 2.0](LICENSE)

![KU-VC demo site: student wallet, verifier desks and documentation in one place](docs/screenshots/demo-hub.png)

---

## What it does

```mermaid
flowchart LR
    REG["🎓 KU Registrar / Clinic<br/><b>Issuer portal :8501</b>"] -- "issue (OpenID4VCI)" --> VC["📱 Student wallet :8503<br/>credentials + device key"]
    VC -- "signed presentation (OpenID4VP)" --> LIB["📚 Library<br/>sees: photo, name"]
    VC -- "ID + health card, one request" --> CLI["🏥 Clinic / Dhulikhel Hospital<br/>sees: photo, name, health card"]
    VC -- "presentation or QR" --> EMP["💼 Employer<br/>sees: enrolled + fit"]
    REG -. "revoke (W3C status list)" .-> VC
    GH["🌐 GitHub Pages<br/>KU public key (did:web)<br/>no KU database needed"]
    LIB -.-> GH
    CLI -.-> GH
    EMP -.-> GH
```

| | |
|---|---|
| **Issue** | Three W3C VC 2.0 credential types, signed with Ed25519 by `did:web:ashimst.github.io:ku-vc` |
| **Hold** | A browser student wallet (own app, own key) that shows every OpenID4VCI step live, plus MOSIP Inji Web ([WALLET.md](docs/WALLET.md)) |
| **Present** | Desks send a one-time request; the wallet answers with a presentation signed by its key (OpenID4VP), so a copied or replayed credential is refused; one request can ask for several credentials |
| **Verify** | Bilingual (English + नेपाली) verifier desks; wallet request, camera, QR image or JSON; ≈ 0.5-1 s per check |
| **Protect privacy** | Each desk sees only what it needs; the verification log is anonymous; revocation is herd-private |
| **Detect fraud** | Tampered → *Invalid*, out of date → *Expired*, revoked → *Revoked*, wrong card → *Wrong type* |
| **Extend in Python** | A new verifier desk is one ~25-line Python file ([EXTENDING.md](docs/EXTENDING.md)) |
| **Separate parties** | Issuer, wallet and verifier are separate apps on separate ports; the verifier has its own database and cannot reach KU's |
| **Prove it** | 52 automated end-to-end tests; ≈ 2 GiB RAM; NPR 0 running cost |

---

## Quick start

Prerequisites: Windows 11 + WSL2 (Ubuntu) + Docker Desktop, about 10 GB RAM for WSL, and internet access
(for `did:web` and JSON-LD context resolution).

```bash
cd ~/ku-vc/infra
./start.sh                                   # builds the Python image, starts 14 containers, migrates, smoke-tests
cd ~/ku-vc
.venv/bin/python scripts/prepare_demo.py     # optional: realistic demo activity + demo-kit/ QR codes
.venv/bin/pytest -q                          # 52 end-to-end tests (~3 min, incl. two revocation waits)
```

| What | URL |
|---|---|
| **Demo home** (start here) and **all documentation, with diagrams** | http://localhost:8500 · http://localhost:8500/docs |
| **Issuer portal** (KU back office, this laptop only) | http://localhost:8501 |
| **Verifier desks** (Library · Clinic · Employer · Sports Meet) | http://localhost:8502 |
| **Student wallet** (issuance and presentation, step by step) | http://localhost:8503 |
| MOSIP Inji Verify UI | http://localhost:3000 |
| MOSIP Inji Web wallet | http://localhost:3004 |
| Inji Certify issuer metadata | http://localhost:8091/.well-known/openid-credential-issuer |
| Issuer DID document | https://ashimst.github.io/ku-vc/did.json |

Stop with `infra/stop.sh`. Back up with `infra/backup.sh`, restore with `infra/restore.sh`.

**Presenting?** Follow [DEMO.md](DEMO.md): a 12-minute script with talking points, fallbacks and likely questions.

---

## Screens

**Student wallet:** issuance step by step (OpenID4VCI), key created on the device.

![Student wallet with the eight issuance steps](docs/screenshots/wallet-issuance-steps.png)

**Wallet request (OpenID4VP):** the clinic asks for two credentials; the student approves; the wallet signs.

| Desk request | Wallet: approve | Clinic: accepted |
|---|---|---|
| ![Desk request](docs/screenshots/vp-desk-request.png) | ![Wallet consent](docs/screenshots/vp-wallet-consent.png) | ![Clinic accepted](docs/screenshots/vp-clinic-accepted.png) |

| Issue | Verify | Revoke |
|---|---|---|
| ![Wallet card](docs/screenshots/admin-wallet-card.png) | ![Library accepted](docs/screenshots/verify-library-accepted.png) | ![Revoked](docs/screenshots/verify-revoked.png) |
| Wallet card with PixelPass QR and one-click "Present to…" | Library sees photo, name, school, and nothing else | Same credential after revocation |

| Clinic | Business rule (Python extension) | Tampered |
|---|---|---|
| ![Clinic](docs/screenshots/verify-clinic-health.png) | ![Sports meet](docs/screenshots/verify-sports-policy-failed.png) | ![Tampered](docs/screenshots/verify-tampered.png) |

---

## Architecture at a glance

```mermaid
flowchart TB
    subgraph KU["KU-VC · Python (this repo) · one app per party"]
        AP["Issuer portal<br/>:8501 🔒"]
        WA["Student wallet<br/>:8503 (browser key)"]
        VP["Verifier desks<br/>:8502"]
        HO["Demo home + docs<br/>:8500"]
        AU["ku-auth<br/>mock OAuth · :8088"]
        POL["policies/*.py<br/>verifier plugins"]
    end
    subgraph MOSIP["MOSIP Inji 1.0.0-rc.1 · configured, not modified"]
        CE["Inji Certify"]
        VE["Inji Verify"]
        WEB["Inji Web + Mimoto"]
    end
    PG[("PostgreSQL 15<br/>KU db · verifier db (own login)")]
    GH["GitHub Pages<br/>did:web + JSON-LD"]
    AP --> CE
    WA --> AU
    WA --> CE
    WA -- "presentation" --> VE
    VP --> VE
    VP --> POL
    CE --> AU
    CE --> PG
    AP -- "KU db" --> PG
    VP -- "ku_verifier db" --> PG
    VE --> GH
    WEB --> CE
```

Full diagrams (issuance, verification, revocation sequences, network boundaries, data model):
**[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

---

## Credential types

| Type | Claims | Used by |
|---|---|---|
| `KUStudentIDCredential` | student_id, full_name, date_of_birth, gender, school, programme, enrolment_year, valid_until, photo | Library & exam hall |
| `KUStudentHealthCredential` | student_id, blood_group, allergies, vaccinations, fitness_for_sports, last_checkup_date, issuing_clinic | Campus clinic / Dhulikhel Hospital |
| `KUStudentFitnessCredential` | student_id, full_name, school, valid_until, fitness_for_sports | Internship employer, sports meet |

Synthetic edge cases: `KU-2020-SOS-0001`…`0005` expired · `KU-2023-SOA-0006`…`0010` unfit ·
`KU-2026-SOMED-0011`…`0015` missing optional fields · hero student `KU-2025-SOE-0016` (Anjali Ghimire).

---

## Repository map

```
ku-vc/
├── kuvc/                    shared library: issuer, verifier, presentation (OpenID4VP), revocation, QR, DB, CLI
├── admin-portal/            issuer portal :8501 (FastAPI + Jinja2 + HTMX, server-side SVG charts)
├── student-wallet/          student wallet :8503 (browser JS: WebCrypto key, jsonld.js) + relay
├── verifier-pages/          verifier desks :8502 + policies/ plugin folder (one file per desk)
├── demo-home/               demo home + /docs :8500 (renders this repository's Markdown)
├── auth-service/            ku-auth: stand-in OAuth2 server (student ID + PIN, PKCE) issuing RS256 tokens
├── data-generator/          synthetic student / health data generator (Faker, seeded)
├── did-web/                 did:web document publisher (GitHub Pages)
├── credential-templates/    KU JSON-LD contexts + logo (published to GitHub Pages)
├── infra/                   docker-compose, Inji config, SQL, start/stop/backup/smoke-test scripts
├── scripts/                 prepare_demo.py, bulk_issue.py (extension examples)
├── tests/                   pytest end-to-end suite (+ Phase 1 poc_verify_loop.py)
└── docs/                    ARCHITECTURE, EXTENDING, screenshots, examples
```

---

## Documentation

Every document below is also readable inside the running demo at **http://localhost:8500/docs**, with Mermaid diagrams drawn, next to the wallet and desks it describes.

| Document | For | Contents |
|---|---|---|
| [DEMO.md](DEMO.md) | Presenters | 12-minute live script, fallbacks, Q&A |
| [docs/WALLET.md](docs/WALLET.md) | Everyone | Student wallets: issuance and presentation (OpenID4VP) step by step, Inji Web |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Engineers, reviewers | Context, network, separation of concerns, issuance / verification / presentation / revocation flows, data model |
| [docs/EXTENDING.md](docs/EXTENDING.md) | Developers | Add verifier desks, rules, scripts, portal pages, credential types |
| [SECURITY_PRIVACY.md](SECURITY_PRIVACY.md) | Reviewers, DPO | Threat model, data minimisation, key management, exposure rules |
| [PROPOSAL_EVIDENCE.md](PROPOSAL_EVIDENCE.md) | AI4DPI reviewers | What was built, measured results, mapping to Track 5 |
| [MIGRATION_NOTES.md](MIGRATION_NOTES.md) | Operators | Phase 1 → 2 changes, Inji rc.1 quirks, path to production |
| [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) | Everyone | Honest list of what does not work yet |
| [record-demo.md](record-demo.md) | Presenters | How to record a demo video |
| [SETUP_LOG.md](SETUP_LOG.md) | Operators | Phase 1 environment setup log |

---

## Status

| Phase | Scope | State |
|---|---|---|
| 1 · POC | Inji stack, did:web, 3 credential types, issue/verify/tamper/expiry | ✅ done |
| 2 · Pre-proposal MVP | Postgres data provider, Admin Portal, revocation, 4 verifier desks, student wallets (browser + Inji Web), wallet requests with holder binding (OpenID4VP), one app per party, E2E tests, in-app docs | ✅ done (Cloudflare Tunnel: config ready, not enabled) |
| 3 · Pilot (proposed) | Real wallets (Inji Wallet), eSignet login, SD-JWT selective disclosure, offline verification, HSM keys | 📋 proposed |

Built with [MOSIP Inji](https://docs.inji.io/) · W3C [VC Data Model 2.0](https://www.w3.org/TR/vc-data-model-2.0/) ·
[Bitstring Status List](https://www.w3.org/TR/vc-bitstring-status-list/) · OpenID4VCI · OpenID4VP · FastAPI.
