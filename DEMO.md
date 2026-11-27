# KU-VC Live Presentation Script

**Length:** 12 minutes plus Q&A (a 6-minute cut is at the end).
**Audience:** AIT AI4DPI reviewers, KU leadership, partner institutions. No prior knowledge of verifiable credentials assumed.
**Everything shown is real:** real signatures, real verification, real revocation. All people and data are synthetic.

```mermaid
timeline
    title 12-minute flow
    0-1 min   : The problem
    1-3 min   : Issue a credential (Admin Portal)
    3-6 min   : Verify at three desks
    6-8 min   : Fraud and revocation
    8-10 min  : Extend it live in Python
    10-12 min : Dashboard and evidence
```

---

## Before you present (T-15 minutes)

```bash
# in WSL (Ubuntu)
cd ~/ku-vc/infra && ./start.sh                     # recreates all containers, waits, runs smoke test (≈2-3 min)
cd ~/ku-vc && .venv/bin/python scripts/prepare_demo.py   # clean dashboard + real activity + demo-kit/ (≈30 s)
.venv/bin/pytest -q                                 # optional: 52 green tests (≈3 min)
```

Open these browser tabs in order:

| Tab | URL | Why |
|---|---|---|
| 1 | https://ashimst.github.io/ku-vc/did.json | KU's public key on the internet |
| 0 | http://localhost:8500/ | Demo home: the four apps, the demo path, all docs (EN + नेपाली) |
| 2 | http://localhost:8501/students/KU-2025-SOE-0016 | Issuer portal, hero student Anjali |
| 3 | http://localhost:8503/ | Student wallet (its own app): issuance and presentation step by step |
| 3b | http://localhost:8502/ | Verifier desks (their own app) |
| 4 | http://localhost:8501/ | Dashboard (for the ending) |
| 5 | VS Code with `verifier-pages/policies/` open | Live extension |
| 6 | http://localhost:3000 | MOSIP Inji Verify UI (backup proof of interoperability) |

**Sign-ins you will need:** the Issuer portal (tabs 2 and 4) asks for `admin` / `ku-admin-2026` (`KU_ADMIN_PASSWORD`
in `infra/.env`), so sign in before the talk. The KU student sign-in asks for a PIN: `2007` for Anjali
(`KU-2025-SOE-0016`), `2002` for `KU-2020-SOS-0001` and `KU-2023-SOA-0006`.

**Checklist:** internet only for tab 1 (verification uses a local pinned copy of KU's `did.json` and contexts) · laptop charger · browser zoom 110 % ·
`demo-kit/` folder open in Explorer (`\\wsl.localhost\Ubuntu\home\acer\ku-vc\demo-kit`) as a camera fallback.

---

## Minute 0-1 · The problem

> "Today a KU student proves who they are with a laminated card and a photocopy. The library can't tell if it's fake,
> the hospital re-asks for blood group and allergies, and an employer calls the registrar to check enrolment.
> Each check either leaks too much data or can't be trusted."

> "A **verifiable credential** is a digitally signed version of that card. It sits in the student's phone. Anyone can
> check it in about one second without calling KU, and each checker sees only what they need."

Show **tab 1** (`did.json`):

> "This is KU's public key, published on the open internet. That's the only thing a verifier needs to trust us.
> No database access, no API contract."

---

## Minute 1-3 · Issue a credential

### From the student's side (recommended)

**Tab 3**, the student wallet. Leave **Presentation pace** ticked.

> "This is Anjali's wallet. It runs in the browser and has just created its own key; KU never sees it."

Press **+ Add credential → Student ID Card**. The KU sign-in page opens; keep `KU-2025-SOE-0016`, enter the PIN
`2007` and press **Sign in and issue**. Back in the wallet, the right-hand panel lights up step by step.

> "Watch the panel. The wallet discovered what KU offers, Anjali signed in at KU, the wallet got a token and a
> nonce, signed a proof with its own key, and MOSIP Inji Certify read her record from Postgres and signed the
> credential. Each step shows what was exchanged and how long it took. That's OpenID4VCI, the same protocol
> national ID wallets use."

Open **Inji Certify issues and signs the credential** and point at `credentialSubject.id` (the wallet's key),
`credentialStatus` (the revocation slot) and the Ed25519 `proof`. Then press **Show QR code**.

Add the **Health Card** and the **Fitness Credential** too (untick *Presentation pace* to make it quick).

> "Notice the badges in the top bar: the wallet is its own app on port 8503, the desks are on 8502, KU's portal on
> 8501. Different parties, different apps. The desks have their own database and can't even log in to KU's."

### From the registrar's side

**Tab 2**, Anjali Ghimire's record. Point at the enrolment record and the health card.

> "This is the registrar's view. The data comes from the university's Postgres database. MOSIP Inji Certify reads it
> directly when it issues."

Click **Issue Student ID Card**. The wallet card opens.

> "In under a second: OpenID4VCI, the same protocol national ID systems use. A token for Anjali, a database lookup,
> and an Ed25519 signature from KU's key. It also reserved a revocation slot. Remember that for later."

Show the **QR code**:

> "The whole credential, photo included, is in this QR. It's compressed with MOSIP's PixelPass format, so even
> MOSIP's own verifier app can read it."

Optionally expand **Raw W3C Verifiable Credential** and point at `issuer`, `validUntil`, `credentialStatus` and `proof`.

---

## Minute 3-6 · Verify at three desks (data minimisation)

**Tab 3b**, *Library & Exam Hall*. The **Wallet request** tab is open. Press **Request from wallet**, then
**Open in KU student wallet ↗** (on a phone, the student would scan the QR).

> "The desk doesn't scan a picture. It sends a one-time request, signed by the verifier. The wallet shows who's asking
> and exactly which fields they'll see."

In the wallet press **Share**. Point at steps 4-5 on the right: the presentation is built and **signed on the device**.
Switch back to the desk tab.

> "Green tick, and two new checks: *presented by the holder*, signed with the key the credential was issued to, and
> *fresh*, answering this desk's challenge. And look at what the librarian sees: photo, name, school. **Not** date of
> birth, programme or health data."

**Campus Clinic** → **Request from wallet** → open in wallet → **Share**.

> "The clinic asks for two credentials in one go: the student ID, to match the photo to the patient, and the health
> card. Both signed by the same wallet key, both for the same student."

**Internship Employer**: same, with the Fitness Credential (or use the wallet's **Present ↗** button for speed).

> "The employer gets 'enrolled, fit for work', and nothing medical. This is why KU issues a separate minimal
> credential: privacy by design."

Point out the bilingual labels: *"Every desk is in English and Nepali."*

**Scan mode:** the *Scan QR*, *QR image* and *Paste* tabs still verify a credential's own QR (for example the PDF
from MOSIP Inji Web, or `demo-kit/*_qr.png`). Say why the wallet request is the default: *"a scanned QR proves the
credential is real, not that it's yours."*

---

## Minute 6-8 · Fraud and revocation

**Forgery.** Verifier tab 3b → *Library* → **Paste / JSON file** → load `demo-kit/TAMPERED_student_id.json`.

> "Someone changed one field: the name. The signature breaks and the credential is rejected as tampered. You can't
> forge a KU credential without KU's private key."

**Expired.** Load `demo-kit/aayush_student_id_EXPIRED_qr.png` in the *QR image* tab.

> "A genuine KU credential, but past its valid-until date. Rejected as expired."

**Copied credential.** *(Optional, 30 s.)* In a terminal: `cd ~/ku-vc && .venv/bin/pytest -q tests/test_presentation.py -k copied`.

> "That test copies Anjali's credential into another wallet and presents it, signed with the thief's key. Inji Verify
> refuses it: not presented by the holder. A replayed presentation is refused too."

**Revocation, live.** Back in the Issuer portal → **Issued credentials**. Anjali's wallet credentials are listed as
*Student's own wallet*: KU holds no copy, only Inji Certify's ledger entry. Open the Student ID → **Revoke this
credential**.

> "The phone was stolen. KU flips one bit in a public, signed status list, the W3C Bitstring Status List standard.
> Every verifier checks that list, and KU never learns who is checking."

In the wallet, open the Student ID and press **Check status** right away. It's probably still *Valid*.

> "Inji publishes the list every minute. Let's continue and come back."

*(Return after the next section: **Check status** says *Revoked*, and a new Library wallet request is refused.)*

---

## Minute 8-10 · Extend it live in Python

**Tab 5**, VS Code: open `verifier-pages/policies/library.py`.

> "Every desk is one small Python file: which credentials it accepts, which fields it may see, and any rules.
> Watch me add a new desk for **Dhulikhel Hospital clinical internships**."

In a WSL terminal:

```bash
cp ~/ku-vc/docs/examples/hospital_internship.py ~/ku-vc/verifier-pages/policies/
docker restart ku-verifier-pages
```

Show the file's rule function `must_be_medical_student` for 10 seconds. Refresh **tab 3b**: a new desk appears.

> "No Java, no change to MOSIP, no database change. Twenty-five lines of Python."

Optional: in the Admin Portal issue an ID for `KU-2026-SOMED-0011` (medical, accepted), then present Anjali's
(engineering, rejected by the rule).

Afterwards, to reset: `rm ~/ku-vc/verifier-pages/policies/hospital_internship.py && docker restart ku-verifier-pages`.

Now go back to the revoked credential: wallet **Check status** → *Revoked*; Library **Request from wallet** → ⊘ **Revoked**. 🎯

---

## Minute 10-12 · Dashboard and evidence

**Tab 4**, dashboard.

> "Every verification you just watched is here: by desk and by result, with the average verification time.
> The log is anonymous by design, and it isn't even KU's: it lives in the verifier's own database, and KU's portal
> only receives the totals."

Close with:

> "Everything runs on one laptop with about 2 GB of RAM and costs nothing. It's built on MOSIP Inji, the open-source DPI
> stack, with 52 automated end-to-end tests. With AI4DPI support, the next step is a pilot with real wallets for one
> KU school and Dhulikhel Hospital."

---

## 6-minute cut

1. Problem + `did.json` (45 s)
2. Wallet: add an ID, watch the 8 steps → Library wallet request → Share (1 min 30 s)
3. Clinic: one request for ID + health card (1 min 15 s)
4. Tampered JSON → rejected; Revoke → (later) revoked (1 min 30 s)
5. Dashboard + close (1 min)

---

## If something goes wrong

| Symptom | Fix (say "let me use the backup" and keep talking) |
|---|---|
| Verifier shows **Verifier unavailable** | `docker restart ku-verify-service`, wait 30 s. Meanwhile show `demo-kit/` and the dashboard |
| Every result is **Invalid** | The pinned `did.json` no longer matches Certify's key (e.g. after a fresh database volume): `cd ~/ku-vc && .venv/bin/python did-web/publish_did.py && bash infra/context-cache/build.sh`, then `docker restart ku-verify-service` |
| Issuer portal shows a sign-in page | Sign in with `admin` / `ku-admin-2026`; the session lasts 8 hours and ends when the portal restarts |
| KU sign-in says "Invalid Student PIN" | The PIN is the student's synthetic birth year: `2007` for `KU-2025-SOE-0016` |
| Issue button gives an error | `cd ~/ku-vc/infra && ./start.sh` (≈2 min), or show the pre-issued cards at http://localhost:8501/credentials |
| Camera doesn't start | Use the **Wallet request** tab (no camera needed), the **QR image** tab with `demo-kit/*_qr.png`, or **Paste / JSON file** |
| Wallet says "Missing credential" | The wallet holds no matching credential bound to its key: **+ Add credential**, then **New wallet request** at the desk |
| Wallet request shows "expired" | Requests last 5 minutes. Press **New wallet request** |
| Revoked still shows Accepted | Normal for up to ~60 s (status-list batch job). Come back to it |
| Page looks unstyled | Hard refresh (Ctrl + F5) |

Health check at any time: `~/ku-vc/infra/smoke_test.sh`.

---

## Likely questions

| Question | Short answer |
|---|---|
| Does the verifier need KU's database? | No. Only KU's public key (`did.json`) and the public status list. |
| Can a student share their credential with a friend? | Not through a wallet request: the credential is bound to a key on the student's device (`did:jwk`), and the desk only accepts a presentation signed with that key over its own one-time challenge (OpenID4VP holder binding, tested). A plain scanned QR can be copied, which is why scan mode is only the fallback. |
| Why are there four ports? | Issuer, student and verifier are different parties. Separate apps give separate browser origins (the desks can't touch the wallet's key) and least-privilege data access (the verifier's database login can't reach KU's). |
| Why not just a QR with a URL to KU's server? | That makes KU a tracking point and a single point of failure. Here verification is offline-capable in principle and private by design. |
| Is the data real? | No. 100 synthetic students, generated avatars, and a synthetic clinic. |
| Why MOSIP? | Open-source DPI already used by national ID programmes. KU-VC only configures it, so upgrades stay easy. |
| What does it cost to run? | NPR 0 today: one laptop, GitHub Pages, and optionally a free Cloudflare Tunnel. |
| Can it do selective disclosure? | It uses purpose-specific credentials today; SD-JWT is the roadmap item ([KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md)). |

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [PROPOSAL_EVIDENCE.md](PROPOSAL_EVIDENCE.md) · [SECURITY_PRIVACY.md](SECURITY_PRIVACY.md)
