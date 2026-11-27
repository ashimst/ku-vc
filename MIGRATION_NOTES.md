# Migration Notes: Phase 1 → Phase 2, and the road to production

For operators. Covers what changed, why, how to re-apply it to a fresh machine, and the MOSIP Inji
`1.0.0-rc.1` quirks we hit. Every item was verified on 27 November 2026.

---

## 1. What changed in Phase 2

```mermaid
flowchart LR
    subgraph P1["Phase 1 (POC)"]
        a1["MockCSVDataProviderPlugin<br/>ku_combined.csv"]
        a2["VC Data Model 1.1<br/>no credentialStatus"]
        a3["ku-auth run by hand<br/>(uvicorn on host)"]
        a4["Scripts only"]
    end
    subgraph P2["Phase 2 (MVP)"]
        b1["PostgresDataProviderPlugin<br/>certify.ku_students / ku_health_cards"]
        b2["VC Data Model 2.0<br/>+ Bitstring Status List revocation"]
        b3["ku-auth, Admin Portal, Verifier Pages<br/>in Docker Compose"]
        b4["kuvc library · CLI · 24 pytest E2E tests<br/>local W3C context cache"]
    end
    a1 --> b1
    a2 --> b2
    a3 --> b3
    a4 --> b4
```

| Area | Phase 1 | Phase 2 | Files |
|---|---|---|---|
| Data source | CSV mounted into Certify | Postgres tables read by `PostgresDataProviderPlugin` | `infra/config/ku_tables.sql`, `certify-postgres-ku.properties`, `seed_ku_tables.sh` |
| Spring profile | `default,csvdp-ku` | `default,postgres-ku` (CSV profile kept as fallback) | `infra/.env` → `CERTIFY_ACTIVE_PROFILE` |
| VC format | `credentials/v1`, `issuanceDate`/`expirationDate` | `ns/credentials/v2`, `validFrom`/`validUntil`, `credentialStatus` | `infra/build_certify_sql.py` → `certify_init.sql` + `certify_vcdm2_migrate.sql` |
| Revocation | none | `POST /v1/certify/credentials/status` (Admin Portal / `kuvc.revocation`) | `kuvc/revocation.py` |
| ku-auth | host process | container `ku-auth` (Certify resolves it by Docker DNS; `extra_hosts` removed) | `infra/docker-compose.yml` |
| Apps | — | Admin Portal :8501, Verifier Pages :8502 (one image `ku-vc-python:1.0`) | `admin-portal/`, `verifier-pages/`, `infra/python-apps.Dockerfile` |
| Context loading | live from w3.org | pinned W3C contexts via `ku-context-cache` on `ctx_net` | `infra/context-cache/` |
| Startup | `docker compose up` | `infra/start.sh` (force-recreate, waits, smoke test) | `infra/start.sh`, `infra/smoke_test.sh` |

**Not changed:** the issuer DID, its key, the GitHub Pages documents, and the three credential types and their claims.
Phase 1 credentials (VCDM 1.1) still verify; they just cannot be revoked.

---

## 2. Re-applying Phase 2 on an existing Phase 1 database

Fresh volumes get everything from the init scripts (`01`-`05` in `docker-entrypoint-initdb.d`). For a database
created during Phase 1:

```bash
cd ~/ku-vc/infra
P="docker exec -i ku-postgres psql -v ON_ERROR_STOP=1 -U postgres -d postgres"
$P < config/certify_schema_fix.sql          # capacity -> capacity_in_kb (upstream drift, see §3.2)
./seed_ku_tables.sh                         # create KU tables + load the 100 synthetic students
python3 build_certify_sql.py                # regenerate certify_init.sql + certify_vcdm2_migrate.sql
$P < config/certify_vcdm2_migrate.sql       # switch the 3 credential configs to VCDM 2.0 in place
sed -i 's/default,csvdp-ku/default,postgres-ku/' .env
./context-cache/build.sh                    # local W3C contexts + truststores
./start.sh                                  # recreate everything, wait, smoke-test
cd .. && .venv/bin/pytest -q                # expect 52 passed
```

Rollback to the CSV provider: set `CERTIFY_ACTIVE_PROFILE=default,csvdp-ku` in `infra/.env` and run `./start.sh`.

---

## 3. MOSIP Inji 1.0.0-rc.1 quirks (and the workaround for each)

### 3.1 Revocation needs VC Data Model 2.0
Certify appends `credentialStatus` **only** when the credential config's `context` contains
`https://www.w3.org/ns/credentials/v2` (`CertifyIssuanceServiceImpl`, ~line 240). With `credentials/v1`, the
`credential_status_purpose = {revocation}` setting is silently ignored. **Fix:** VCDM 2.0 templates (§1).

### 3.2 Schema drift: `status_list_credential.capacity`
`docker-compose-injistack/certify_init.sql` (tag v1.0.0-rc.1) creates `capacity`; the rc.1 image expects
`capacity_in_kb` (as in `db_scripts/` and upgrade script `0.12.2_to_0.13.0`). The first revocable issuance fails with
`column slc1_0.capacity_in_kb does not exist`. A full column diff against upstream `db_scripts` DDL showed this is the
**only** difference. **Fix:** `infra/config/certify_schema_fix.sql` (idempotent; init script `05`).

### 3.3 Status update API takes the list *ID*, not its URL
`POST /v1/certify/credentials/status` looks up `statusListCredential` as a database key (UUID), and rejects the
request with `status_id_mismatch` if `credentialStatus.id` is sent and differs from it. The VC itself carries the full
URL. **Fix:** `kuvc.revocation.set_revoked()` sends the last path segment and omits `id`.

### 3.4 Revocation is batched
Status changes are applied by a scheduled job (`mosip.certify.batch.status-list-update.cron-expression`, default every
minute). Expect 17-60 s before verifiers see `REVOKED`.

### 3.5 Inji Verify re-downloads JSON-LD contexts every time
Two fetches of `https://www.w3.org/ns/credentials/v2` per verification, no cache; w3.org returns HTTP 429 to bursts.
The symptom is false `INVALID`/`ERROR` results under load, which can persist until the burst window passes.
**Fix:** `ku-context-cache` (nginx aliased as `www.w3.org` on a private network + local CA in the JVM truststores).

### 3.6 PostgresDataProviderPlugin SQL rules
- The plugin runs native SQL through Certify's own datasource (`inji_certify`, schema `certify`); `:id` = token `sub`.
- Each **column alias** becomes a Velocity variable. A `NULL` renders literally as `${column}`, so optional text
  columns are `NOT NULL DEFAULT ''` and nullable dates use `CONCAT(col)`.
- The mapping is a SpEL map literal, so the SQL cannot contain single quotes. Hibernate parses `:name`, so no `::`
  casts; use `CAST(x AS VARCHAR)`.
- Required: `mosip.certify.integration.scan-base-package=io.mosip.certify.postgresdataprovider.integration`.

### 3.7 Docker Desktop single-file bind mounts
Editing a mounted config file with a tool that writes a new file (new inode) leaves the running container pointing
at the old file. A plain restart then fails with *"error mounting … no such file or directory"*.
**Fix:** `infra/start.sh` always uses `--force-recreate`. After recreating `ku-certify`, `ku-certify-nginx` is
restarted because nginx caches the upstream IP.

### 3.8 Stale container aliases
A container created outside the current compose definition (the Phase 1 `ku-verify-service`) lacked its service
alias, so `verify-service` did not resolve from new containers. `--force-recreate` fixes this too.

### 3.9 Phase 1 note still valid
`mosip.certify.authn.jwk-set-uri=http://ku-auth:8088/.well-known/jwks.json`, and `oidckeystore.p12` must be mounted
read-write for Mimoto.

### 3.10 Inji Web wallet download (Mimoto rc.1)
Three changes, all configuration, made the MOSIP Inji Web wallet issue KU credentials end to end:

| Symptom | Cause | Fix |
|---|---|---|
| "Secure authorization could not be started" (`POST /issuers/{id}/authorize` → 401) | Our `mimoto-default.properties` predated rc.1's guest DPoP flow | `mosip.security.csrf-ignore-urls` / `ignore-auth-urls` aligned with upstream rc.1 (`/issuers/**`, `/v2/get-token/**`) |
| Download 500, `Connect to http://localhost:8088` | ku-auth metadata advertised a host-only `token_endpoint` | ku-auth now advertises `http://ku-auth:8088/oauth/token`; `authorization_endpoint` (browser) stays on localhost. Restart Mimoto after changing it (it caches metadata). |
| Download 400, `Credential endpoint must use HTTPS` | Hard-coded in Mimoto rc.1 `CredentialApiClient` | `mosip_certify_domain_url=https://certify-nginx`; certify-nginx listens on 443 with a cert from the local CA; Mimoto mounts `context-cache/truststore/mimoto-cacerts` |

Side effects of the HTTPS identifier: the proof-of-possession `aud` is now `https://certify-nginx`
(`KUVC_PROOF_AUDIENCE`), and new credentials point their status list at `https://certify-nginx/...`. Credentials issued
earlier still point at `http://certify-nginx:80/...`, which keeps working because nginx still listens on 80.

### 3.11 One app per party (ports 8500-8503)
| Port | App | Was |
|---|---|---|
| 8500 | `demo-home/`: demo home + `/docs` | `:8502/` and `:8502/docs` |
| 8501 | `admin-portal/`: Issuer portal | unchanged |
| 8502 | `verifier-pages/`: verifier desks at `/` (`/verify` redirects) | also hosted the hub, wallet and docs |
| 8503 | `student-wallet/`: wallet at `/`, KU sign-in returns to `/callback`, relay at `/api` | `:8502/wallet` |

Data: the desks' `verify_logs` moved to a new database `ku_verifier` with its own login `ku_verifier`
(`infra/config/06_ku_verifier_db.sh`), which has no `CONNECT` on `inji_certify`, `inji_mimoto` or `inji_verify`.
The Issuer portal reads verification totals from the verifier's `GET /api/stats`, and lists issued credentials from
Inji Certify's `ledger` (every channel) instead of its own copies; the short-lived `channel` column was dropped.
`infra/migrate.sh` (run by `start.sh`) applies all of this to an existing volume, moving old log rows across. FastAPI's
own API explorer is at `/api/docs` in every app.

### 3.12 Inji Verify `vp_submission` schema drift
Every OpenID4VP submission failed with `column v1_0.response_code does not exist`: the init SQL we started from predates
rc.1's response-code columns. `infra/config/verify_schema_fix.sql` adds `response_code`, `response_code_expiry_at`,
`response_code_used` and makes `vp_token` / `presentation_submission` nullable, matching upstream
`db_scripts/inji_verify/ddl/verify-vp_submission.sql`.

### 3.13 OpenID4VP details that cost time
- `nonce` must be at least 16 URL-safe characters, or `POST /v2/vp-request` returns 400.
- DCQL `claims[].path` for `ldp_vc` is resolved **relative to `credentialSubject`**: `["photo"]`, not
  `["credentialSubject", "photo"]` (else `VP_TOKEN_CLAIM_NOT_FOUND`).
- A VC 2.0 credential can't sit in a v1 presentation (protected-term redefinition); the VP uses
  `["https://www.w3.org/ns/credentials/v2", "https://w3id.org/security/suites/jws-2020/v1"]`.
- `vp_token` is `{dcql_query_id: [VP]}`; with several credential queries, send one VP per query, all signed by the same key.
- Before the wallet answers, `GET /vp-result/{txn}` returns 404 `NO_VP_SUBMISSION`; poll that rather than the
  long-polling `/vp-request/{id}/status` (55 s).
- The request object's `response_uri` is the Verify UI's public address (`localhost:3000/v1/verify/...`); the wallet
  relay maps it, and `request_uri`, to the internal `verify-service:8080`.

---

## 4. Upgrading MOSIP Inji later

1. Read the upstream `db_upgrade_script/inji_certify/sql/<from>_to_<to>_upgrade.sql` and apply it in order.
2. Re-run the schema diff (build a scratch DB from `db_scripts/inji_certify/ddl.sql` and compare
   `information_schema.columns`), and drop `certify_schema_fix.sql` once upstream matches.
3. Check whether `credentialStatus` still requires VCDM 2.0 and whether the status API still takes the list ID.
4. Check whether Inji Verify now caches contexts; if so, `ku-context-cache` becomes optional.
5. Run `.venv/bin/pytest -q`. The suite covers every behaviour listed above.

---

## 5. Path to production (Phase 3 proposal)

```mermaid
flowchart LR
    A["Phase 2 POC<br/>laptop · synthetic"] --> B["Pilot<br/>1 school + Dhulikhel Hospital"]
    B --> C["University-wide"]
    A -. "eSignet / KU SSO<br/>Inji Wallet<br/>HSM keys<br/>KU domain did:web" .-> B
    B -. "SD-JWT VC<br/>offline verifier cache<br/>monitoring + backups<br/>DPIA" .-> C
```

| Component | POC | Production |
|---|---|---|
| Authentication | `ku-auth` mock | eSignet or KU SSO, consent screen |
| Holder wallet | Admin Portal demo wallet | Inji Wallet (mobile) / Inji Web |
| Issuer DID | `did:web:ashimst.github.io:ku-vc` | `did:web:ku.edu.np` (KU-controlled) |
| Keys | PKCS12 in a Docker volume | HSM / cloud KMS via PKCS#11 |
| Selective disclosure | purpose-specific credentials | SD-JWT VC (`dc+sd-jwt`) |
| Verification | online (`did:web`) | offline-capable verifier with pinned DID/context cache |
| Hosting | one laptop + optional Cloudflare Tunnel | KU data centre / national DPI cloud |
