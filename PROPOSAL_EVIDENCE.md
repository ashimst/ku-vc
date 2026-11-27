# Evidence for the AI4DPI Proposal (Track 5: Verifiable Credential Use Cases, Health Focus)

**Applicant:** Kathmandu University DPI AI Lab
**Artefact:** KU-VC: a working verifiable-credential system for student ID, health and fitness credentials on MOSIP Inji
**Status:** Phase 2 pre-proposal MVP complete (27 November 2026). All data synthetic.

---

## 1. Summary

KU-VC shows, on a single laptop at zero running cost, the full lifecycle of a university's verifiable credentials:
**issue → hold → present → verify → revoke**. It uses the open-source **MOSIP Inji** stack unmodified, plus a small
Python layer that KU's lab can extend. The health focus is a **student health card** that a campus clinic or
Dhulikhel Hospital can trust instantly, paired with a minimal **fitness credential** for employers that carries no medical data.

---

## 2. What was built

| Capability | Evidence | Where |
|---|---|---|
| 3 W3C VC 2.0 credential types (ID, Health, Fitness) | Issued and verified in tests | `infra/build_certify_sql.py`, `tests/test_e2e.py::test_issue_and_verify_each_type` |
| Issuer identity on the open web | `did:web:ashimst.github.io:ku-vc` (HTTP 200) | https://ashimst.github.io/ku-vc/did.json |
| Registrar back office | Dashboard, CRUD, issue, revoke | `admin-portal/`, screenshots in `docs/screenshots/` |
| Database-backed issuance | Edits apply at next issuance; inactive students blocked | `test_data_comes_from_postgres`, `test_deactivated_student_cannot_be_issued` |
| Standard revocation | W3C Bitstring Status List; `SUCCESS` → `REVOKED` | `test_revocation_end_to_end` |
| Fraud detection | Tampered name or validity → `INVALID`; expired → `EXPIRED` | `test_tampered_*`, `test_expired_*` |
| Data minimisation per verifier | Library sees 3 claims; employer never sees medical data | `test_library_sees_only_name_photo_school`, `test_employer_never_sees_medical_details` |
| Bilingual verifier desks | English + Nepali on every label and result | `verifier-pages/`, `docs/screenshots/verify-*.png` |
| Interoperable QR | MOSIP PixelPass encoding, round-trip tested | `kuvc/qr.py`, `test_pixelpass_roundtrip_and_size` |
| Python extensibility | New verifier = 1 file; demonstrated live | `verifier-pages/policies/sports_meet.py`, `docs/examples/hospital_internship.py`, `docs/EXTENDING.md` |
| Privacy-preserving metrics | Verification log with no personal data | `test_verifications_are_logged_without_personal_data` |
| Hardened local deployment | Admin Portal on 127.0.0.1 only; DB not published | `test_admin_portal_bound_to_localhost_only`, `test_postgres_not_published_to_host` |
| Separation of parties | Issuer, wallet, verifier as separate apps / origins; verifier's DB login refused by KU's database | `tests/test_separation.py` |
| Holder binding (OpenID4VP) | Wallet signs a presentation over the desk's challenge; copied credential and replayed presentation refused; clinic gets two credentials in one request | `tests/test_presentation.py` |
| Revocation of credentials KU holds no copy of | Issuer portal revokes a wallet-held credential via Inji Certify's ledger | `test_issuer_revokes_wallet_credential_via_ledger` |
| Interoperability with MOSIP's own wallet | Inji Web downloads KU credentials; its QR verifies at KU desks | [docs/WALLET.md](docs/WALLET.md#4-the-mosip-inji-web-wallet) |

---

## 3. Measured results

All figures were measured on the development laptop (Windows 11, WSL2 with 10 GB / 4 vCPU, Docker 29.9) on 27 November 2026.

| Metric | Result | Method |
|---|---|---|
| Automated end-to-end tests | **52 / 52 passed** in 172 s (incl. three real revocation waits) | `.venv/bin/pytest -q` |
| Issuance latency (OpenID4VCI, signed VC) | median **101 ms**, p95 109 ms | 20 issuances, `kuvc.issuer` |
| Verification latency (Inji Verify: signature + did:web + validity + status list) | median **530 ms**, p95 547 ms | 20 verifications, `kuvc.verifier` |
| Revocation propagation | **17-60 s** | `test_revocation_end_to_end`, manual runs |
| Verification reliability under burst load | **30 / 30** rapid verifications succeed, previously 0 / 30 (before local context cache) | `ku-context-cache`, see MIGRATION_NOTES §3.5 |
| QR payload (PixelPass, Base45 chars) | ID with photo 2,888 · Health 1,359 · Fitness 1,227 | `kuvc.qr.encode` |
| Memory footprint, full stack | **≈ 2 GiB** across 14 containers | `docker stats --no-stream` |
| Presentation in the browser (canonicalise + sign, ES256) | ≈ 0.2-0.3 s per credential on a laptop | wallet step timings |
| Running cost | **NPR 0** (laptop + GitHub Pages; Cloudflare Tunnel free tier optional) | — |
| Synthetic dataset | 100 students across all 7 KU schools, with expired, unfit and missing-field edge cases | `data-generator/` |

---

## 4. Mapping to Track 5 themes

| Theme | How KU-VC addresses it |
|---|---|
| **Health use case** | Student health card verified at the campus clinic / Dhulikhel Hospital; fitness-for-sports status reused by employers and sports events without exposing medical history. |
| **Built on DPI** | MOSIP Inji Certify / Verify / Web / Mimoto 1.0.0-rc.1 used as published (configuration only); OpenID4VCI; OpenID4VP (DCQL); W3C VC 2.0; Bitstring Status List; `did:web`. |
| **Privacy & trust** | Signature-based trust without database lookups; holder-bound presentations (OpenID4VP); data minimisation per verifier; herd-private revocation; anonymous metrics in the verifier's own database; one app per party ([SECURITY_PRIVACY.md](SECURITY_PRIVACY.md)). |
| **Inclusion** | Bilingual English / Nepali interface; QR works from a printed card or a phone screen; verifier needs only a browser. |
| **Local capacity** | All KU-specific logic in Python; extension guide with worked examples ([docs/EXTENDING.md](docs/EXTENDING.md)); 52 automated tests as a safety net. |
| **Openness** | Apache 2.0; synthetic data generator included; reproducible with `infra/start.sh`. |
| **Honesty about gaps** | [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md): offline verification, selective disclosure, mock authentication, demo wallet. |

---

## 5. Contributions back to the MOSIP community

Findings documented in [MIGRATION_NOTES.md §3](MIGRATION_NOTES.md#3-mosip-inji-100-rc1-quirks-and-the-workaround-for-each) that are worth reporting upstream:

1. `docker-compose-injistack/certify_init.sql` schema drift (`capacity` vs `capacity_in_kb`).
2. `credentialStatus` silently omitted for VC 1.1 contexts even when a status purpose is configured.
3. Status API requires the list ID rather than the URL carried in the VC (`status_id_mismatch`).
4. Inji Verify fetches JSON-LD contexts on every verification; w3.org rate-limits cause false `INVALID` results.

---

## 6. Proposed next phase

| Work package | Outcome |
|---|---|
| Real authentication (eSignet / KU SSO) | Students obtain credentials themselves, with consent |
| Inji Wallet pilot (one school, ~300 students) | Credentials on students' own phones |
| Dhulikhel Hospital clinic integration | Health card used at registration; measured time saved per visit |
| SD-JWT selective disclosure | One health credential, many minimal presentations |
| Offline verifier kit | Pinned DID/context cache for low-connectivity sites |
| Evaluation | Verification counts, error rates, user feedback (EN/NE), privacy review |

---

## 7. How reviewers can reproduce

```bash
cd ~/ku-vc/infra && ./start.sh          # ≈ 3 min on first run
cd ~/ku-vc && .venv/bin/pytest -q       # 52 passed
.venv/bin/python scripts/prepare_demo.py
# Demo home http://localhost:8500 · Issuer portal :8501 · Verifier desks :8502 · Student wallet :8503
```

A 12-minute walkthrough is in [DEMO.md](DEMO.md).
