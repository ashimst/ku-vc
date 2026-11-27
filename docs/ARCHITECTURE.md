# KU-VC Architecture

> How the Kathmandu University Verifiable Credential proof of concept is put together, and why.
> Diagrams are [Mermaid](https://mermaid.js.org/). They render on GitHub, and in VS Code with the
> *Markdown Preview Mermaid Support* extension.

**Contents**
1. [The idea in one picture](#1-the-idea-in-one-picture--the-trust-triangle)
2. [System context](#2-system-context)
3. [Containers, ports and network boundaries](#3-containers-ports-and-network-boundaries)
4. [Software layers — where Python fits](#4-software-layers--where-python-fits)
5. [Issuance flow](#5-issuance-flow-openid4vci)
6. [Verification flow](#6-verification-flow)
7. [Revocation flow](#7-revocation-flow-w3c-bitstring-status-list)
8. [Data model](#8-data-model)
9. [Anatomy of a KU credential](#9-anatomy-of-a-ku-credential)
10. [Credential types and who sees what](#10-credential-types-and-who-sees-what)
11. [Backup and recovery](#11-backup-and-recovery)
12. [Design decisions](#12-design-decisions)

---

## 1. The idea in one picture: the trust triangle

```mermaid
flowchart LR
    I["🎓 Issuer<br/><b>Kathmandu University</b><br/>signs credentials"]
    H["📱 Holder<br/><b>Student</b><br/>keeps credentials in a wallet"]
    V["🏥 Verifier<br/><b>Library · Clinic · Employer</b><br/>checks credentials"]
    R[("🌐 Public trust anchor<br/>did:web on GitHub Pages<br/>KU public key + vocabulary")]

    I -- "1 · issues signed VC" --> H
    H -- "2 · presents (signed by the wallet)" --> V
    V -. "3 · fetches KU public key<br/>(no call to KU's database)" .-> R
    I -. "publishes public key once" .-> R
```

A **verifiable credential** (VC) is a digitally signed statement, such as "this person is an enrolled KU student"
or "blood group B+". A verifier needs only KU's *public* key, so verification works without access to KU's
database, without an API agreement, and without KU learning where the student went.

---

## 2. System context

```mermaid
flowchart TB
    subgraph Internet["Public internet (zero cost)"]
        GHP["GitHub Pages<br/>did.json · JSON-LD contexts · logo"]
        W3C["w3.org / w3id.org<br/>standard JSON-LD contexts"]
        CF["Cloudflare Tunnel (optional)<br/>HTTPS for phones"]
    end

    subgraph Laptop["One laptop · Windows 11 + WSL2 + Docker"]
        subgraph Inji["MOSIP Inji stack 1.0.0-rc.1 (configured, not modified)"]
            CERT["Inji Certify<br/>issuer"]
            VER["Inji Verify<br/>service + UI"]
            WEB["Inji Web + Mimoto<br/>browser wallet"]
        end
        subgraph KU["KU-VC Python services (this repo): one app per party"]
            AUTH["ku-auth<br/>student sign-in (ID + PIN)"]
            ADMIN["Issuer portal :8501<br/>KU back office"]
            WAL["Student wallet :8503<br/>browser wallet + relay"]
            VP["Verifier desks :8502<br/>EN + नेपाली"]
            HOME["Demo home + docs :8500"]
        end
        PG[("PostgreSQL 15<br/>KU db · verifier db (separate login)")]
    end

    Staff(["KU registrar / clinic staff"]) --> ADMIN
    Student(["Student"]) --> WAL
    Student --> WEB
    Desk(["Library · Clinic · Employer desk"]) --> VP
    ADMIN --> CERT
    WAL --> AUTH
    WAL --> CERT
    WAL -- "presentation (OpenID4VP)" --> VER
    VP --> VER
    CERT --> PG
    CERT --> AUTH
    ADMIN --> PG
    VP --> PG
    VER --> GHP
    VER --> W3C
    CF -.-> VP
    CF -.-> WAL
    CF -.-> VER
    CF -.-> WEB
```

---

## 3. Containers, ports and network boundaries

Every published port is bound to **127.0.0.1 only**. Postgres and Redis have **no** host port.
Only services marked 🌐 may be exposed through Cloudflare Tunnel. The Admin Portal (🔒) never is.

```mermaid
flowchart LR
    subgraph Host["Host ports · 127.0.0.1 only"]
        direction TB
        P8500["8500 Demo home + docs"]
        P8501["8501 Issuer portal 🔒"]
        P8502["8502 Verifier desks 🌐"]
        P8503["8503 Student wallet 🌐"]
        P3000["3000 Inji Verify UI 🌐"]
        P8080["8080 Inji Verify API 🌐"]
        P3004["3004 Inji Web 🌐"]
        P8099["8099 Mimoto"]
        P8091["8091 Certify via nginx 🌐"]
        P8090["8090 Certify direct"]
        P8088["8088 ku-auth"]
    end

    subgraph Net["Docker network ku_network (internal)"]
        direction TB
        home["ku-demo-home"]
        admin["ku-admin-portal"]
        vp["ku-verifier-pages"]
        wal["ku-student-wallet"]
        vui["ku-verify-ui"]
        vs["ku-verify-service"]
        web["ku-inji-web"]
        mim["ku-mimoto"]
        ng["ku-certify-nginx"]
        cert["ku-certify"]
        auth["ku-auth"]
        pg[("ku-postgres<br/>no host port")]
        rd[("ku-redis<br/>no host port")]
    end

    P8500 --- home
    P8501 --- admin
    P8502 --- vp
    P8503 --- wal
    P3000 --- vui
    P8080 --- vs
    P3004 --- web
    P8099 --- mim
    P8091 --- ng
    P8090 --- cert
    P8088 --- auth

    admin --> cert
    admin -- "inji_certify" --> pg
    admin -. "anonymous stats" .-> vp
    vp --> vs
    vp -- "ku_verifier only" --> pg
    wal --> auth
    wal --> cert
    wal --> vs
    home -. "desk list" .-> vp
    vui --> vs
    web --> mim
    mim --> ng
    ng --> cert
    mim --> rd
    cert --> auth
    cert --> pg
    vs --> ng
```

| Container | Image | Host port | Role |
|---|---|---|---|
| `ku-postgres` | `postgres:15` | — | DBs `inji_certify` (KU tables + Certify), `inji_mimoto`, `inji_verify`, and `ku_verifier` (the desks' own, login `ku_verifier`) |
| `ku-redis` | `redis:7-alpine` | — | Mimoto cache |
| `ku-auth` | `ku-vc-python:1.0` | 8088 | Stand-in OAuth server: student ID + PIN checked against KU's database, PKCE S256; RS256 tokens with `sub=<student_id>` |
| `ku-certify` | `injistack/inji-certify-with-plugins:1.0.0-rc.1` | 8090 | Issuer: OpenID4VCI, signing, status list |
| `ku-certify-nginx` | `nginx:stable` | 8091 | Public face of Certify + static issuer config |
| `ku-mimoto` / `ku-inji-web` | `injistack/mimoto` / `inji-web:1.0.0-rc.1` | 8099 / 3004 | Browser wallet |
| `ku-verify-service` / `ku-verify-ui` | `injistack/inji-verify-*:1.0.0-rc.1` | 8080 / 3000 | Verification engine + MOSIP scanner UI |
| `ku-demo-home` | `ku-vc-python:1.0` | 8500 | Demo home and `/docs` (renders the repo's Markdown); no database |
| `ku-admin-portal` | `ku-vc-python:1.0` | 8501 | Issuer portal (FastAPI + Jinja2 + HTMX); the only app with KU's database |
| `ku-verifier-pages` | `ku-vc-python:1.0` | 8502 | Verifier desks: policy-driven, scan or wallet request; own database `ku_verifier` |
| `ku-student-wallet` | `ku-vc-python:1.0` | 8503 | Student wallet (browser) + relay to ku-auth / Certify / Verify; no database |
| `ku-context-cache` | `nginx:stable` | — | Answers as `www.w3.org` on private `ctx_net` (Certify + Verify only): pinned W3C JSON-LD contexts |

Footprint: **≈ 2 GiB RAM** across 14 containers (`docker stats --no-stream`).

### Separation of concerns

Issuer, holder and verifier are different parties, so each has its own app, port and data:

| | Issuer portal (8501) | Student wallet (8503) | Verifier desks (8502) | Demo home (8500) |
|---|---|---|---|---|
| Database | `inji_certify` (KU tables + read-only Certify ledger) | none | `ku_verifier` only | none |
| Database login | `postgres` | — | `ku_verifier` (no `CONNECT` on any MOSIP or KU database) | — |
| Browser origin | `localhost:8501` | `localhost:8503`: holder key and credentials live here | `localhost:8502` | `localhost:8500` |
| Talks to | Inji Certify (issue, revoke), verifier `/api/stats` | ku-auth, Inji Certify, Inji Verify (relay) | Inji Verify | verifier `/api/desks` |

Because the port is part of a browser origin, no desk page can read the wallet's storage or use its key.
The issuer sees verification activity only as anonymous totals the verifier chooses to publish. KU's register of
issued credentials is Inji Certify's own `ledger` table, which records every issuance whichever wallet received it,
so the issuer can revoke credentials it never held a copy of. `tests/test_separation.py` pins all of this down.

### Why a local context cache?

```mermaid
flowchart LR
    subgraph Before["Before: every verification"]
        V1["Inji Verify"] -- "GET /ns/credentials/v2 ×2" --> W3["www.w3.org"]
        W3 -- "HTTP 429 under bursts" --> V1
    end
    subgraph After["After: ctx_net"]
        V2["Inji Verify"] -- "GET /ns/credentials/v2" --> CC["ku-context-cache<br/>alias www.w3.org<br/>pinned files + local CA"]
        C2["Inji Certify"] --> CC
        CC -. "unknown paths only<br/>cached 30 days" .-> W4["www.w3.org"]
    end
```

Inji Verify rc.1 downloads the VC 2.0 context twice per verification and never caches it. w3.org answers bursts
with HTTP 429 (measured: 32 of 40), which surfaced as false `INVALID` results. The cache is configuration only: an
nginx container, a local CA added to the two JVM truststores, and a Docker network alias.
See [`infra/context-cache/build.sh`](../infra/context-cache/build.sh).

---

## 4. Software layers: where Python fits

The Inji components are used **as published**. KU customises them only through properties files, SQL,
Velocity templates and JSON-LD contexts (no Java). All KU-specific behaviour is in Python.

```mermaid
flowchart TB
    subgraph Apps["Applications (one per party)"]
        A1["admin-portal/app.py<br/>dashboard · CRUD · issue · revoke (ledger)"]
        A2["verifier-pages/app.py<br/>scan or wallet request · policy · log"]
        A6["student-wallet/<br/>browser wallet (JS) + relay.py"]
        A3["python -m kuvc<br/>command-line tool"]
        A4["tests/test_e2e.py<br/>pytest suite"]
        A5["scripts/prepare_demo.py<br/>demo data from real calls"]
    end
    subgraph Plugins["Extension points (plain Python)"]
        P1["verifier-pages/policies/*.py<br/>one file = one verifier"]
        P2["kuvc/credentials.py<br/>credential type registry"]
    end
    subgraph Lib["kuvc: shared library"]
        L1["issuer.py · OpenID4VCI client"]
        L2["verifier.py · Inji Verify client"]
        L3["revocation.py · status-list client"]
        L4["qr.py · PixelPass QR"]
        L5["db.py · SQLAlchemy models (KU + ledger)"]
        L6["presentation.py · OpenID4VP"]
    end
    subgraph Inji["MOSIP Inji (configuration only)"]
        C1["Inji Certify"]
        C2["Inji Verify"]
    end
    A1 --> Lib
    A2 --> Lib
    A3 --> Lib
    A4 --> Lib
    A6 --> Lib
    A5 --> A1
    A5 --> A2
    A2 --> P1
    P2 -.-> A1
    P2 -.-> A2
    L1 --> C1
    L3 --> C1
    L2 --> C2
    L6 --> C2
```

[EXTENDING.md](EXTENDING.md) explains how to add features at each layer.

---

## 5. Issuance flow (OpenID4VCI)

```mermaid
sequenceDiagram
    autonumber
    actor Staff as KU staff
    participant AP as Admin Portal
    participant AU as ku-auth
    participant CE as Inji Certify
    participant DB as Postgres (KU tables)

    Staff->>AP: Click "Issue Student ID Card" for KU-2025-SOE-0016
    AP->>AU: POST /oauth/token (student_id, scope=ku_student_id_vc_ldp)
    AU-->>AP: RS256 access token (sub = KU-2025-SOE-0016)
    AP->>CE: POST /nonce
    CE-->>AP: c_nonce
    Note over AP: Demo wallet creates a P-256 holder key (did:jwk)<br/>and signs a proof-of-possession JWT over c_nonce
    AP->>CE: POST /issuance/credential (Bearer token + proof JWT)
    CE->>AU: Fetch JWKS, validate token
    CE->>DB: SELECT … FROM certify.ku_students WHERE student_id = :sub AND is_active
    DB-->>CE: Row (name, photo, school, valid_until …)
    Note over CE: Fill Velocity template (VC Data Model 2.0)<br/>reserve a Bitstring Status List slot<br/>sign with Ed25519 (did:web:ashimst.github.io:ku-vc)
    CE-->>AP: Signed Verifiable Credential (JSON-LD)
    AP->>DB: Keep demo-wallet copy in ku_issued_credentials (POC only)
    AP-->>Staff: Wallet card + PixelPass QR
```

The scope-to-SQL mapping lives in
[`infra/config/certify-postgres-ku.properties`](../infra/config/certify-postgres-ku.properties).
A student edited in the Admin Portal gets the new values in the very next credential, with no restart.

### Issuance into the student's own wallet

The same flow runs from the student's side in the student wallet (http://localhost:8503), with two differences: the student signs in on KU's page (authorization-code flow instead of the portal asking for a token), and the holder key and proof are created in the student's browser with WebCrypto. MOSIP Inji Web follows the same path through Mimoto. Both are described step by step in [WALLET.md](WALLET.md).

---

## 6. Verification flow

```mermaid
sequenceDiagram
    autonumber
    actor Desk as Library desk
    participant VP as Verifier Page /verify/library
    participant VS as Inji Verify service
    participant GH as GitHub Pages (did:web)
    participant SL as Certify status list
    participant LOG as verify_logs (ku_verifier db)

    Desk->>VP: Scan QR (camera / image / paste)
    VP->>VP: PixelPass decode → VC JSON
    VP->>VS: POST /v1/verify/vc-verification
    VS->>GH: Resolve did:web:ashimst.github.io:ku-vc → public key
    VS->>GH: Fetch KU JSON-LD context
    VS->>VS: Check Ed25519 signature + validFrom / validUntil
    VS->>SL: Fetch status list, read bit at statusListIndex
    VS-->>VP: SUCCESS | INVALID | EXPIRED | REVOKED
    VP->>VP: Apply policy: accepted type? rules? which claims to show?
    VP->>LOG: INSERT time, credential_type, page, result, duration_ms (no personal data)
    VP-->>Desk: ✓ Accepted / ✕ Rejected + only the allowed claims (EN + नेपाली)
```

### Verifier decision logic

```mermaid
flowchart TD
    S([QR / JSON received]) --> D{Decodes as a VC?}
    D -- no --> X1[/"✕ DECODE_ERROR"/]
    D -- yes --> C{Inji Verify result}
    C -- INVALID --> X2[/"✕ Tampered or forged"/]
    C -- EXPIRED --> X3[/"⌛ Expired"/]
    C -- REVOKED --> X4[/"⊘ Revoked by KU"/]
    C -- SUCCESS --> T{Type accepted<br/>by this policy?}
    T -- no --> X5[/"✕ WRONG_TYPE"/]
    T -- yes --> R{All policy rules pass?}
    R -- no --> X6[/"✕ POLICY_FAILED"/]
    R -- yes --> OK[/"✓ ACCEPTED<br/>show disclosed claims only"/]
```

### Wallet requests (OpenID4VP): proving the presenter is the holder

Scanning a credential's own QR proves the credential is genuine, but not that the person showing it is its holder:
a screenshot can be replayed. In a **wallet request** the desk sends a one-time challenge and the student's wallet
answers with a **Verifiable Presentation** signed by the key the credentials were issued to.

```mermaid
sequenceDiagram
    autonumber
    actor Desk as Clinic desk (:8502)
    participant VS as Inji Verify
    actor Student as Student wallet (:8503, browser)
    participant R as Wallet relay
    Desk->>VS: POST /v2/vp-request (client_id, nonce, DCQL: ID + health card, fields)
    VS-->>Desk: transactionId, requestId (request object signed by the verifier)
    Desk-->>Student: QR / link: /present?client_id=…&request_uri=…
    Student->>R: fetch request_uri
    R->>VS: GET /v2/vp-request/{id}
    VS-->>Student: who asks, which credentials and fields, nonce, response_uri
    Student->>Student: match credentials bound to this device key · student taps Share
    Student->>Student: build VP per credential · URDNA2015 canonicalise (jsonld.js) · sign ES256 (WebCrypto)
    Student->>R: vp_token {query: [VP]} + state
    R->>VS: POST /v2/vp-submission/direct-post
    VS->>VS: DCQL match · challenge = nonce · domain = client_id
    VS->>VS: each VC: KU signature, validity, status list · VP signature · holder = credentialSubject.id
    Desk->>VS: GET /vp-result/{transactionId} (polling)
    VS-->>Desk: SUCCESS / FAILED + per-credential status
    Desk->>Desk: policy: types asked for, same student, rules · show only allowed fields
```

| Attack (tested) | Result |
|---|---|
| Replay a presentation made for another request | refused: `NONCE_VALIDATION_FAILED` |
| Copy someone's credential and sign with your own key | refused: holder binding fails ("not presented by the holder") |
| Tamper with the presentation signature | `FAILED` |
| Answer the clinic with only the ID card | refused: does not satisfy the DCQL query |

Proof format: `JsonWebSignature2020` (ES256, detached JWS, `b64:false`) over URDNA2015 canonical N-Quads, VC Data
Model 2.0 context, holder `did:jwk`. The wallet and the Python reference (`kuvc/presentation.py`) load the same
pinned JSON-LD contexts (`kuvc/contexts/`). More in [WALLET.md](WALLET.md#2-presenting-to-a-desk-openid4vp).

---

## 7. Revocation flow (W3C Bitstring Status List)

```mermaid
sequenceDiagram
    autonumber
    actor Staff as KU staff
    participant AP as Admin Portal
    participant CE as Inji Certify
    participant JOB as Certify batch job (every 60 s)
    participant VS as Inji Verify
    actor Desk as Any verifier

    Staff->>AP: Revoke credential #7 ("lost phone")
    AP->>CE: POST /v1/certify/credentials/status<br/>{statusListCredential: list-id, statusListIndex: 77615, status: true}
    CE-->>AP: 200 (status transaction queued)
    JOB->>JOB: Flip bit 77615, re-sign the status list credential
    Desk->>VS: Verify the same credential
    VS->>CE: GET status list → bit 77615 = 1
    VS-->>Desk: REVOKED
```

A status list is one signed, compressed bitstring with over 100,000 slots. Every verifier downloads the whole list,
so KU never learns *which* credential is being checked. This is "herd privacy".

---

## 8. Data model

```mermaid
erDiagram
    ku_students ||--o| ku_health_cards : has
    ku_students ||--o{ ku_issued_credentials : "was issued"
    ku_students {
        varchar student_id PK "KU-2025-SOE-0016"
        varchar full_name
        date date_of_birth
        varchar gender
        varchar school
        varchar programme
        int enrolment_year
        date valid_until
        text photo "data URI (synthetic avatar)"
        bool is_active "false = no new credentials"
    }
    ku_health_cards {
        varchar student_id PK
        varchar blood_group
        text allergies
        text vaccinations
        varchar fitness_for_sports "fit or unfit"
        date last_checkup_date
        varchar issuing_clinic
    }
    ku_issued_credentials {
        bigint id PK
        varchar credential_id "VC id (unique)"
        varchar student_id FK
        varchar credential_type
        varchar status_list_credential
        bigint status_list_index
        timestamptz revoked_at
        jsonb vc_json "portal demo wallet copy, POC only"
    }
    ledger {
        int id PK "Inji Certify's own table"
        varchar credential_id
        varchar credential_type
        jsonb indexed_attributes "student_id, school"
        jsonb credential_status_details "status list id + index"
    }
    verify_logs {
        bigint id PK
        timestamptz timestamp
        varchar credential_type
        varchar page
        varchar result
        int duration_ms
    }
```

`verify_logs` lives in a **separate database**, `ku_verifier`, owned by the verifier's own login, and is
deliberately not linked to students. Inji Certify's own tables (`credential_config`, `ledger`,
`status_list_credential`, …) live in `inji_certify`, schema `certify`; the issuer portal reads `ledger` (which
Certify fills for every issuance, with the `student_id` from `mosip.certify.indexed-mappings`) to list and revoke
credentials held only by students' wallets.
DDL: [`infra/config/ku_tables.sql`](../infra/config/ku_tables.sql).

---

## 9. Anatomy of a KU credential

```jsonc
{
  "@context": [
    "https://www.w3.org/ns/credentials/v2",                               // W3C VC Data Model 2.0
    "https://ashimst.github.io/ku-vc/contexts/ku-student-id-context.json", // KU vocabulary → schema.org
    "https://w3id.org/security/suites/ed25519-2020/v1"                    // signature-suite terms
  ],
  "type": ["VerifiableCredential", "KUStudentIDCredential"],
  "id": "https://ashimst.github.io/ku-vc/credentials/7f30098f-…",
  "issuer": "did:web:ashimst.github.io:ku-vc",                            // → https://ashimst.github.io/ku-vc/did.json
  "validFrom": "2026-11-27T10:10:14Z",
  "validUntil": "2029-08-31T23:59:59Z",                                   // from ku_students.valid_until
  "credentialSubject": {
    "id": "did:jwk:eyJrdHkiOiJFQyIs…#0",                                  // holder's key (binding)
    "student_id": "KU-2025-SOE-0016", "full_name": "Anjali Ghimire",
    "school": "School of Engineering", "programme": "BE Computer Engineering",
    "photo": "data:image/png;base64,…"                                     // synthetic geometric avatar
  },
  "credentialStatus": {                                                   // revocation slot
    "type": "BitstringStatusListEntry", "statusPurpose": "revocation",
    "statusListIndex": "77615",
    "statusListCredential": "http://certify-nginx:80/v1/certify/credentials/status-list/03b0a630-…"
  },
  "proof": {
    "type": "Ed25519Signature2020", "proofPurpose": "assertionMethod",
    "verificationMethod": "did:web:ashimst.github.io:ku-vc#eIhpl_7I_…",
    "proofValue": "z5xpWc5StaHG…"                                          // any change to the data breaks this
  }
}
```

**QR encoding.** The JSON (≈ 2.9 KB with the photo) is packed with MOSIP **PixelPass**: JSON → CBOR → zlib → Base45.
The result is ≈ 2.9 K alphanumeric characters in a version-33 QR code, in the same format that MOSIP's own Inji tools use.

---

## 10. Credential types and who sees what

| Claim | Student ID | Health Card | Fitness | Library sees | Clinic sees | Employer sees | Sports Meet\* sees |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| student_id | ✓ | ✓ | ✓ | | ✓ | | (health card) |
| full_name | ✓ | | ✓ | ✓ | | ✓ | ✓ |
| photo | ✓ | | | ✓ | | | |
| school | ✓ | | ✓ | ✓ | | ✓ | ✓ |
| date_of_birth, gender, programme, enrolment_year | ✓ | | | | | | |
| valid_until | ✓ | | ✓ | | | ✓ | |
| blood_group, allergies, vaccinations | | ✓ | | | ✓ | | |
| last_checkup_date, issuing_clinic | | ✓ | | | ✓ | | (date only) |
| fitness_for_sports | | ✓ | ✓ | | ✓ | ✓ | ✓ + rule |

\* *Sports Meet* is the Python extension example. See [EXTENDING.md](EXTENDING.md).

**Selective disclosure.** An `ldp_vc` signature covers the whole credential, so a verifier *technically* receives every
claim in the credential it is shown. KU-VC limits this in two ways:
- **Purpose-specific credentials.** The Fitness credential carries no medical details.
- **Verifier pages that display only allowed claims.**

True cryptographic selective disclosure (SD-JWT VC) is on the roadmap. See [KNOWN_LIMITATIONS.md](../KNOWN_LIMITATIONS.md).

---

## 11. Backup and recovery

```mermaid
flowchart LR
    PG[("infra_postgres-data<br/>volume")] -->|"pg_dumpall"| B1["backups/&lt;ts&gt;/postgres_all.sql"]
    KEYS[("infra_certify-keys<br/>volume · Ed25519 PKCS12")] -->|"tar czf"| B2["backups/&lt;ts&gt;/certify-keys.tar.gz"]
    B1 -->|"./restore.sh"| PG
    B2 -->|"./restore.sh"| KEYS
```

The signing key volume is the crown jewel. Losing it means KU can no longer issue credentials under the published
`did:web` key; leaking it means anyone can forge KU credentials. See [SECURITY_PRIVACY.md](../SECURITY_PRIVACY.md).

---

## 12. Design decisions

| Decision | Why | Trade-off |
|---|---|---|
| **MOSIP Inji, configuration only** | Open-source DPI already used in national ID programmes; no fork to maintain | Bound to rc.1 behaviour and quirks ([MIGRATION_NOTES.md](../MIGRATION_NOTES.md)) |
| **`did:web` on GitHub Pages** | Free, globally reachable, human-readable trust anchor | Verifiers need internet to resolve it (offline limitation) |
| **VC Data Model 2.0 + Bitstring Status List** | Inji Certify rc.1 adds `credentialStatus` only for v2 contexts; standard, privacy-preserving revocation | Status-list URL is internal until a public Certify domain is configured |
| **Postgres data provider** | Registrar edits apply at the next issuance; no CSV redeploy | Certify reads the KU tables directly (same DB) |
| **Python for all KU logic** | Matches the KU DPI AI Lab skill set; small, testable FastAPI apps | — |
| **One Python image, source bind-mounted** | Edit code, restart the container; no rebuild during demos | Not a production packaging pattern |
| **Verifier policies as Python plugins** | A new verifier = one file; business rules are code-reviewed and unit-tested | Rules run in the verifier page, not inside Inji Verify |
| **Anonymous `verify_logs`, in the verifier's own database** | Usage metrics without a tracking system; issuer sees totals only | Cannot answer "who verified what", by design |
| **One app per party (4 ports)** | Browser-origin isolation of the wallet; least-privilege data access; clearer story | Four small services instead of one |
| **Wallet requests (OpenID4VP)** | Proves the presenter holds the credential; several credentials at once | Needs the wallet online; scan mode kept as a fallback |
| **Demo wallet in the Admin Portal** | Reliable live demo without phones; holder key still bound via `did:jwk` | In production, keys and VCs live only in the student's wallet |
