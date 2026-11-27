# Known Limitations: KU-VC (MOSIP Inji 1.0.0-rc.1)

This is a proof of concept. This page lists what does **not** work yet, so that nothing in a demo or proposal
overstates the system. Each item gives the cause, its impact, and the proposed fix.

| # | Limitation | Impact | Status / Mitigation |
|---|---|---|---|
| 1 | Verification needs internet (GitHub Pages) | Rural / offline desks cannot verify | **SOLVED**: `ku-context-cache` now pins `www.w3.org`, `w3id.org`, and `ashimst.github.io/ku-vc` (`did.json` + KU contexts) locally on `ctx_net` |
| 2 | Selective disclosure (`dc+sd-jwt`) | Verifier receives every claim in `ldp_vc` | **SOLVED (API/Certify+Verify)**: Added `KUStudentHealthSDJWT` (`dc+sd-jwt`, `ES256`); medical claims are hashed in `_sd` and stripped disclosures verify (`SUCCESS`) in Inji Verify. Browser wallet UI still uses `ldp_vc` + `KUStudentFitnessCredential`. |
| 3 | Status list URL is Docker-internal | Third-party verifiers outside this laptop cannot check revocation | Set a public Certify domain (Cloudflare Tunnel / real host) before issuing |
| 4 | Revocation takes up to ~60 s to appear | Brief window where a revoked VC still verifies | **SOLVED**: `mosip.certify.batch.status-list-update.cron-expression=*/5 * * * * *` reduces window to <=5 s |
| 5 | Browser wallets, not phones | Keys sit in browser storage, not a hardware keystore; the Admin Portal's demo wallet keeps keys server-side | Inji Wallet (mobile) in Phase 3 |
| 6 | Mock authentication (`ku-auth`) | Anyone who knows a student ID could obtain a token | **SOLVED (POC)**: `ku-auth` now verifies `student_id` + `is_active` against Postgres, checks per-student PIN (birth year `YYYY`), and enforces PKCE `S256` |
| 7 | Admin Portal has no login | Must never leave 127.0.0.1 | **SOLVED**: Session-based login (`/login`, HMAC-SHA256 `HttpOnly` cookie, `KU_ADMIN_USER`/`KU_ADMIN_PASSWORD`) + `127.0.0.1` binding |
| 8 | QR codes with photos are dense (version 33) | Older phone cameras may struggle | Larger on-screen QR, QR image upload, or photo-less credential + desk photo check |
| 9 | Inji rc.1 quirks | Workarounds required | See [MIGRATION_NOTES.md](MIGRATION_NOTES.md) |
| 10 | Scan mode has no holder binding | A copied QR passes the *Scan QR* tabs (not the wallet request) | Accept wallet requests (OpenID4VP) only, once every holder has a wallet |
| 11 | Verifier uses KU's DID as `client_id` | Requests are signed "as" KU; wallet shows KU's DID as the requester | **PARTIALLY SOLVED**: `student-wallet` now cryptographically verifies the `EdDSA` signature of Inji Verify's VP request JWT against `/v1/verify/did.json` (`signature_checked: true`). Giving each desk its own separate DID remains a Phase 3 multi-tenant deployment task. |
| 12 | One Postgres server for all parties | Separate databases and a separate verifier login, but one server and one superuser for MOSIP + KU | Separate servers / managed databases per party in production |

---

## 1. Offline verification

Tested by blocking `ashimst.github.io`, `w3id.org` and `www.w3.org` inside `ku-verify-service` after a warm
verification: `POST /v1/verify/vc-verification` returned `INVALID`. `inji-verify-service:1.0.0-rc.1` resolves
`did:web` and JSON-LD `@context` URLs live on every verification, with no persistent cache.

**Partly mitigated (Phase 2):** Inji Verify fetches `https://www.w3.org/ns/credentials/v2` **twice per verification**
with no cache, and w3.org rate-limits bursts (measured: 32 of 40 rapid requests → HTTP 429). That produced spurious
`INVALID`/`ERROR` results under load. The **local context cache** ([`infra/context-cache/`](infra/context-cache/build.sh))
now serves pinned W3C contexts to Certify and Verify on a private network: 30/30 rapid verifications pass, previously 0/30.
KU's own `did.json` and KU contexts are still fetched live from GitHub Pages.

**Remaining step for offline pilots:** extend the same cache pattern to `ashimst.github.io` (pinned `did.json` + KU
contexts, refreshed by script), or use `did:key`. The status list is already local (Certify).

## 2. Selective disclosure

`ldp_vc` with `Ed25519Signature2020` signs the whole credential. The verifier pages **display** only the claims a
policy allows (see the table in [docs/ARCHITECTURE.md §10](docs/ARCHITECTURE.md#10-credential-types-and-who-sees-what)),
but the full credential is sent to the verifier page and to Inji Verify. KU-VC therefore uses **purpose-specific
credentials**: the employer receives a `KUStudentFitnessCredential` that contains no medical information at all.
`inji-certify` rc.1 supports `dc+sd-jwt`, but the rc.1 wallet and verifier are aligned on `ldp_vc`.

## 3. Status list URL

Inji Certify writes `statusListCredential` using `mosip_certify_domain_url` (`http://certify-nginx:80`). That host
resolves only inside the Docker network, which is fine for this laptop's verifiers. For an external verifier, set
the Certify domain URL to a public HTTPS hostname (e.g. via Cloudflare Tunnel) **before** issuing. Already-issued
credentials keep the old URL.

## 4. Revocation latency

`POST /v1/certify/credentials/status` queues a transaction. A batch job (`cron 0 0/1 * * * *`) re-signs the
status list every minute. Measured: revocation visible to Inji Verify after **17-60 s**.

## 5. Wallets

There are three ways a credential reaches a student in this POC:

| Wallet | Holder key | Status |
|---|---|---|
| KU student wallet (http://localhost:8503, its own app) | WebCrypto P-256 in the browser, non-extractable | Works; shows every issuance and presentation step; answers desk requests (OpenID4VP). Browser storage is not a secure element. |
| MOSIP Inji Web (http://localhost:3004) | Created by Mimoto (server side) | Works in guest mode: downloads a PDF card with a QR that every desk accepts. Saving credentials in Inji Web needs Google sign-in, which is not configured. |
| Admin Portal demo wallet | Created by the portal, server side | Kept for a reliable stage demo; described below. |

See [docs/WALLET.md](docs/WALLET.md) for the flows and the configuration Inji Web needed.

### Admin Portal demo wallet

For a reliable live demo, the Admin Portal plays the wallet. It creates the holder key (`did:jwk`), keeps a copy of
the VC in `ku_issued_credentials`, and renders the QR. In production the student's own wallet creates and holds the
key, and the issuer keeps only the status-list pointer. Inji Web (port 3004) is running, but it is not the focus of
this demo.

## 6-7. Authentication

`ku-auth` issues a token for whatever student ID it is given, so it stands in for KU SSO / eSignet. The Admin Portal
has no login because it is a single-operator tool bound to `127.0.0.1`. Both are acceptable **only** with synthetic data.

## 8. QR density

A full Student ID credential with photo becomes about 2,900 Base45 characters, a version-33 QR at error-correction
level L. Laptop webcams and modern phones read it from a screen; the **QR image** upload tab is the reliable fallback.

---

*Last reviewed: 27 November 2026.*
