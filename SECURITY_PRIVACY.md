# Security & Privacy: KU-VC

**Scope:** the Phase 2 proof of concept running on one laptop with **synthetic data only**. This document states what
is protected, how, and what must change before any real student data is used.

---

## 1. Principles

| Principle | How KU-VC applies it |
|---|---|
| **Synthetic data only** | 100 generated students (seeded Faker), geometric avatars, "KU Health Clinic (synthetic)". Real names, IDs, photos or health data must never be entered (the Admin Portal says so on the create form). |
| **Data minimisation** | Purpose-specific credentials (Fitness carries no medical data) plus verifier policies that display only the claims each desk needs. |
| **No phone-home verification** | Verifiers check KU's public key (`did:web`) and a public status list. KU's database is never queried and KU never learns where a credential was shown. |
| **Herd-private revocation** | W3C Bitstring Status List: verifiers download the whole list (100,000+ slots), not "is credential X revoked?". |
| **Anonymous metrics** | `verify_logs` stores time, verifier page, credential type, result and duration. No student ID, name, claim or IP address. It lives in the verifier's own database; KU receives only totals. |
| **Separation of parties** | Issuer portal (8501), student wallet (8503) and verifier desks (8502) are separate apps and browser origins. The verifier's database login (`ku_verifier`) has no `CONNECT` on KU's or MOSIP's databases. The wallet has no database. |
| **Holder binding** | In a wallet request the holder signs a presentation over the desk's one-time challenge with the key the credentials are bound to; Inji Verify checks it. |
| **Least exposure** | Every port is bound to `127.0.0.1`. Postgres and Redis have no host port. The Admin Portal is never tunnelled. |

---

## 2. Trust boundaries

```mermaid
flowchart LR
    subgraph Public["Public / untrusted"]
        Phone["Holder device / browser"]
        Internet["Internet: GitHub Pages, w3.org"]
    end
    subgraph Exposed["May be exposed via Cloudflare Tunnel (HTTPS)"]
        VP["Verifier desks :8502"]
        WA["Student wallet :8503<br/>(key + credentials in the browser)"]
        IV["Inji Verify :3000 / :8080"]
        IW["Inji Web :3004"]
        CN["Certify nginx :8091"]
    end
    subgraph LocalOnly["127.0.0.1 only: never tunnelled"]
        AP["Admin Portal :8501<br/>(password login)"]
        AU["ku-auth :8088<br/>(student ID + PIN)"]
        CE["Certify :8090"]
    end
    subgraph Internal["Docker network only: no host port"]
        PG[("Postgres")]
        RD[("Redis")]
        KEYS[("Signing keys volume")]
    end
    Phone --> VP & WA & IV & IW
    VP & IV --> Internet
    AP --> CE --> KEYS
    CE --> PG
    AP -- "KU db" --> PG
    VP -- "ku_verifier db only" --> PG
    WA --> IV
    WA --> CE
```

---

## 3. Threat model (STRIDE-lite)

| Threat | Example | Control in POC | Residual risk / Phase 3 |
|---|---|---|---|
| **Forged credential** | Edit name or validity in a VC | Ed25519 signature over canonicalised JSON-LD; any change → `INVALID` (tested) | — |
| **Fake issuer** | Attacker signs with own key, claims to be KU | Verifier resolves `did:web:ashimst.github.io:ku-vc`; key must match | GitHub account takeover = issuer takeover → move DID to a KU-controlled domain with DNSSEC/HTTPS |
| **Replay of a lost/stolen credential** | Use someone else's QR, or a copy of their credential | **Wallet request (OpenID4VP):** presentation must be signed by the key in `credentialSubject.id`, over this desk's nonce, for this desk (`domain`). Copied credential → refused; replayed presentation → `NONCE_VALIDATION_FAILED` (both tested). Photo shown; revocation in ≤ 60 s | **Scan mode** still accepts a copied QR: use it only as a fallback. Keys in a hardware keystore (Inji Wallet) in Phase 3 |
| **Malicious verifier page reads the wallet** | Script on a desk page reads the student's credentials or uses the key | Wallet is a separate origin (port 8503); browser storage and IndexedDB are per-origin; key is non-extractable | Phone wallet app in Phase 3 |
| **Fake verifier request** | Phishing request asking for the health card | Wallet shows the requester and the fields; nothing is sent before **Share** | Wallet does not yet verify the request object's signature (EdDSA, by Inji Verify) or a verifier registry |
| **Expired credential reuse** | Graduate keeps using ID | `validUntil` enforced → `EXPIRED` (tested) | — |
| **Over-collection by verifier** | Employer learns medical history | Fitness credential has no medical claims; pages show only allowed claims | Verifier still receives the full VC → SD-JWT in Phase 3 |
| **Verifier tracking** | KU learns where students go | No callback to KU; status list is downloaded whole | Status list host sees the verifier's IP → serve via CDN |
| **Issuer key theft** | Copy `certify-keys` volume | Volume local, never exported except by `backup.sh` | HSM / KMS (Inji supports PKCS#11) |
| **Unauthorised issuance** | Anyone gets a token for any student ID | **Weak**: the browser sign-in checks the student is active in KU's database and asks for a PIN (the synthetic birth year, guessable, no attempt limit) with PKCE S256 when the client sends it. The token endpoint still gives a token for a student ID alone (the Issuer portal's issuance path); port 8088 is `127.0.0.1` only | eSignet / KU SSO with MFA |
| **Admin Portal abuse** | CRUD / revoke without login | Password login (`KU_ADMIN_PASSWORD`, signed HttpOnly session cookie; scripts send `X-Admin-Key`); bound to `127.0.0.1`; never tunnelled. The default password is shown on the sign-in page | KU SSO + role-based access + audit log |
| **Database exposure** | Direct Postgres access | No host port; internal network only; verifier has its own database and login with no access to KU's (tested) | Separate DB *servers* per party, TLS, encryption at rest; KU and MOSIP services still share the superuser |
| **Supply chain** | Malicious image update | Images pinned to exact tags (`1.0.0-rc.1`, `postgres:15`, …); front-end JS vendored at pinned versions | Pin by digest; scan images |
| **Context poisoning / DoS** | w3.org outage or rate limit breaks verification | `ku-context-cache` pins the W3C and w3id.org contexts, KU's contexts, `did.json` and logo; its CA and keys are generated per machine, not committed | A pinned `did.json` must be refreshed when KU's key changes (`build.sh`) |

---

## 4. Data inventory

| Data | Where | Personal? | Retention (POC) |
|---|---|---|---|
| Student records, photos, health cards | `inji_certify.certify.ku_students`, `ku_health_cards` | Synthetic | Until reseeded (`seed_ku_tables.sh`) |
| Demo-wallet credential copies (Issuer portal's demo wallet only) | `certify.ku_issued_credentials.vc_json` | Synthetic | Until `prepare_demo.py` / `/api/demo/reset` |
| Issuance ledger (credential id, status index), every channel | `certify.ledger` (Inji) | Indexed by `student_id`, `school` | Inji default |
| Credentials + holder key in the student wallet | The student's browser (origin `localhost:8503`) | Synthetic; the student's own | Until the student removes them |
| Verification log | `ku_verifier.verify_logs` (verifier's own database) | **No** (by design) | Until reset |
| Presentation requests and submissions | `inji_verify` (Inji Verify) | Contains the presented VCs | Inji default; short-lived requests (5 min) |
| Signing keys (Ed25519, PKCS12) | Docker volume `infra_certify-keys` | Secret | Backed up by `backup.sh` |
| Mock OAuth signing key | `auth-service/auth_key.pem` | Secret (demo) | Persistent |
| Local context-cache CA key | `infra/context-cache/certs/ku-local-ca.key` | Secret (local) | Regenerate with `build.sh` |

**Production rule:** the issuer should keep only what it needs to revoke (credential id, status-list index), never
the credentials themselves. Credentials issued into the student wallet already work this way: the Issuer portal lists
and revokes them from Inji Certify's ledger. `ku_issued_credentials.vc_json` exists only for the portal's demo wallet.

---

## 5. Keys and secrets

- **Issuer key** is generated by Inji Certify into the `certify-keys` volume. Its public part is published in
  `did.json` on GitHub Pages ([`did-web/publish_did.py`](did-web/publish_did.py)). Rotating it means publishing a new
  verification method *before* the old one is removed.
- **`infra/.env`** holds local passwords (`postgres`/`postgres`, Redis `redis`). These are acceptable for a laptop POC and
  must be changed for any shared deployment.
- **Never commit** `infra/.env`, `auth-service/auth_key.pem`, `infra/certs/oidckeystore.p12`, `infra/context-cache/certs/*.key`,
  or backups.

---

## 6. Exposure rules for Cloudflare Tunnel

Expose **only**: Verifier desks (8502), Inji Verify UI/API (3000/8080), Inji Web (3004), Certify via nginx (8091);
optionally the demo home (8500) and the student wallet (8503), which then also needs ku-auth's sign-in page published.
**Never** expose: Issuer portal (8501), Certify direct (8090), Mimoto (8099), Postgres, Redis.
The template is [`infra/cloudflared/config.yml.example`](infra/cloudflared/config.yml.example); it is not enabled by default.

---

## 7. Before using real data: checklist

- [ ] Replace `ku-auth` with eSignet or KU SSO (real authentication, consent screen)
- [ ] Add authentication + roles + audit trail to the Admin Portal
- [ ] Remove the portal's demo wallet (`vc_json`); use Inji Wallet / the student wallet for holders
- [ ] Make wallet requests (OpenID4VP) the only accepted mode at desks; verify request-object signatures in the wallet
- [ ] Separate database servers (or at least logins) per party; give the verifier its own DID as `client_id`
- [ ] Move issuer keys to an HSM/KMS; document rotation
- [ ] Host `did:web` on a KU-controlled domain
- [ ] Public HTTPS status-list URL; CDN in front
- [ ] Data protection impact assessment for health credentials (Nepal Individual Privacy Act 2075)
- [ ] Penetration test of every tunnelled endpoint
- [ ] Retention and deletion policy for every table in §4
