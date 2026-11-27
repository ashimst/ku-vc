# Student Wallets

A student receives KU credentials in a **wallet** and shows them to verifier desks. KU-VC works with two wallets,
both connected to the same issuer (MOSIP Inji Certify) and the same KU sign-in page:

| | KU student wallet | MOSIP Inji Web wallet |
|---|---|---|
| Where | http://localhost:8503 (its own app and browser origin) | http://localhost:3004 |
| Built by | This project (browser JavaScript + a small Python relay) | MOSIP (Inji Web + Mimoto, configuration only) |
| Holder key | Created in the browser with WebCrypto, non-extractable | Created by Mimoto on the server |
| Keeps credentials | Yes, in this browser | Guest mode: downloads a PDF card with a QR code |
| Answers a desk's request (OpenID4VP) | Yes: signs a presentation on the device | Not in guest mode |
| Shows each step | Yes, live, with timings and the data exchanged | No |
| Best for | Explaining issuance and presentation to an audience | Showing interoperability with MOSIP's own wallet |

Both receive the same kind of credential: a W3C VC 2.0 document signed by `did:web:ashimst.github.io:ku-vc`, which
every verifier desk accepts.

---

## 1. Receiving a credential (OpenID4VCI)

The wallet looks like a phone. On the right, a panel lights up each step of the issuance as it happens.

![Student wallet after issuing a Student ID, with all eight steps completed](screenshots/wallet-issuance-steps.png)

| KU sign-in | Wallet with two credentials |
|---|---|
| ![KU sign-in page](screenshots/ku-signin.png) | ![Wallet with Student ID and Health Card](screenshots/wallet-cards.png) |

```mermaid
sequenceDiagram
    autonumber
    participant B as Wallet (browser, :8503)
    participant R as Wallet relay (/api)
    participant A as ku-auth (KU sign-in)
    participant C as Inji Certify
    participant DB as PostgreSQL
    B->>R: issuer metadata?
    R->>C: GET /.well-known/openid-credential-issuer
    C-->>B: 3 credential types, credential endpoint, sign-in server
    B->>B: create P-256 key (WebCrypto, non-extractable, IndexedDB)
    B->>A: redirect to /authorize (scope = credential type, state)
    A-->>B: student signs in, redirect back with code
    B->>R: code
    R->>A: POST /oauth/token (authorization_code)
    A-->>B: access token (sub = student ID)
    B->>R: nonce?
    R->>C: POST /nonce
    C-->>B: c_nonce
    B->>B: sign proof JWT with the device key (ES256)
    B->>R: token + proof
    R->>C: POST /issuance/credential
    C->>DB: scope query: SELECT ... WHERE student_id = :sub
    C->>C: record in its ledger (student_id, status-list slot)
    C-->>B: VC signed by KU (Ed25519Signature2020) with credentialStatus
    B->>B: store in localStorage
```

| # | Step | What the audience sees |
|---|---|---|
| 1 | Discover the issuer | KU's metadata: issuer id, credential endpoint, the three offers and their scopes |
| 2 | Prepare the device key | The holder's `did:jwk`, and that the private key is non-extractable |
| 3 | Sign in at Kathmandu University | The KU sign-in page (student ID + PIN, with PKCE); a one-time authorization code comes back |
| 4 | Exchange the code for a token | Token claims: `sub` = student ID, `scope`, `aud`, `exp` |
| 5 | Get a nonce | Inji Certify's `c_nonce` |
| 6 | Sign a proof of possession | JWT header (`kid` = the device's `did:jwk`) and payload (`aud`, `iat`, `nonce`) |
| 7 | Inji Certify issues the credential | Type, issuer, validity, `credentialSubject.id` (the device key), `credentialStatus`, Ed25519 proof |
| 8 | Saved in this wallet | The credential card appears in the phone |

Each step shows its measured time. The **Presentation pace** switch only adds a pause between steps on screen.

Tap a card to **Show QR code** (the credential itself, for a desk's *Scan QR* tab), **Present** it to a desk,
**Check status** (asks Inji Verify whether it has been revoked) or view the signed JSON.

---

## 2. Presenting to a desk (OpenID4VP)

Scanning a credential's own QR proves the credential is genuine, not that the person showing it is its holder:
a screenshot works just as well. A **wallet request** fixes that. The desk asks for credentials with a one-time
challenge, and the wallet answers with a **Verifiable Presentation** signed by the key the credentials were issued to.

1. At a desk (http://localhost:8502), the **Wallet request** tab is the default. Press **Request from wallet**.
   The desk asks MOSIP Inji Verify for a request and shows it as a QR code and an **Open in KU student wallet** link.
2. The wallet opens the request and shows who is asking and which fields the desk will display.
3. The student taps **Share**. The wallet builds one presentation per requested credential, canonicalises it
   (JSON-LD URDNA2015, in the browser) and signs it with the device key (JsonWebSignature2020, ES256).
4. The presentation goes to Inji Verify, which checks KU's signatures, validity and revocation, the challenge, the
   audience and the holder binding. The desk shows its decision with only its own fields.

| Desk request (clinic asks for two credentials) | Wallet: approve | Desk: accepted |
|---|---|---|
| ![Desk request](screenshots/vp-desk-request.png) | ![Wallet consent](screenshots/vp-wallet-consent.png) | ![Clinic accepted](screenshots/vp-clinic-accepted.png) |

The **clinic** asks for the Student ID *and* the Health Card in one request, so it can match the photo to the patient.
Both must be bound to the same device key and name the same student.

### What it stops (tested in `tests/test_presentation.py`)

| Attempt | Result |
|---|---|
| Show a screenshot of someone else's credential QR at the *Wallet request* tab | Impossible: there is nothing to scan; the desk waits for a signed answer |
| Copy someone's credential into another wallet and present it | Refused: "not presented by the holder" (signature key ≠ `credentialSubject.id`) |
| Replay a presentation made for another request | Refused: `NONCE_VALIDATION_FAILED` |
| Send the clinic only the ID card | Refused: does not satisfy the request |
| Present a revoked credential | *Revoked* |

The *Scan QR*, *QR image* and *Paste* tabs remain as a simple mode, for example for the MOSIP Inji Web PDF card.

### Six steps on screen

| # | Step | Shows |
|---|---|---|
| 1 | Read the desk's request | Verifier id, nonce, requested credentials and fields, where the answer goes |
| 2 | Find matching credentials | Which credentials in this wallet match and are bound to this device |
| 3 | The student approves | Share or Decline; nothing leaves the wallet before this |
| 4 | Build the presentation | Holder, challenge, audience, number of canonical N-Quads |
| 5 | Sign it with this device's key | Proof type, verification method, JWS |
| 6 | Send it to the verifier | `direct_post` to Inji Verify, its response |

---

## 3. Revoking a credential a student holds

KU keeps no copy of credentials issued into a student's own wallet. Inji Certify records every issuance in its own
`ledger` (credential id, `student_id`, status-list slot), and the Issuer portal lists it at
http://localhost:8501/credentials as *Student's own wallet*. **Open → Revoke this credential** flips its bit in the
status list. Within about a minute **Check status** in the wallet, every scan and every wallet request say *Revoked*.

### What stays where

| Item | Where it lives |
|---|---|
| Holder private key | The wallet's browser origin (IndexedDB), non-extractable. Never sent anywhere. |
| Signed credentials | The wallet's browser origin (localStorage). Verifier pages, on another origin, cannot read them. |
| Access token | In memory during issuance only. |
| Record of issuance | Inji Certify's ledger (no claims except the indexed `student_id` and `school`). |

The relay (`/api` on port 8503) exists only because ku-auth's token endpoint, Inji Certify and Inji Verify are on the
internal Docker network. It forwards to those three services only, never sees the private key, and has no database.
It also serves the pinned JSON-LD contexts (`kuvc/contexts/`) used for canonicalisation, so the wallet never fetches
contexts from the internet.

---

## 4. The MOSIP Inji Web wallet

1. Open http://localhost:3004 and choose **Continue as Guest**.
2. Choose **Kathmandu University (KU)**, then a credential type, for example **KU Student ID Credential**.
3. The KU sign-in page opens. Keep `KU-2025-SOE-0016`, enter the PIN `2007` and press **Sign in and issue**.
4. Inji Web shows **Success!** and downloads a PDF card with the credential's QR code.
5. Verify it: open a desk at http://localhost:8502, choose the **QR image** tab and upload a screenshot of the QR
   code, or scan the printed card with the camera.

| Inji Web lists KU's credentials | After signing in at KU |
|---|---|
| ![Inji Web credential types](screenshots/injiweb-credential-types.png) | ![Inji Web success](screenshots/injiweb-success.png) |

Tested on 27 November 2026: the QR in the downloaded PDF (2,910 characters) was accepted at the Library desk, which
showed only photo, name and school, and refused at the Employer desk as the wrong credential type. Its issuance also
appears in the Issuer portal (from the ledger) and can be revoked there.

### What it took (configuration only)

| Problem in rc.1 | Fix |
|---|---|
| Mimoto rejected `POST /issuers/KathmanduUniversity/authorize` (HTTP 401) | `mosip.security.csrf-ignore-urls` and `ignore-auth-urls` aligned with the upstream rc.1 file (`/issuers/**`, `/v2/get-token/**`) |
| Mimoto called `http://localhost:8088/oauth/token` from inside its container | ku-auth advertises its internal address `http://ku-auth:8088/oauth/token` as `token_endpoint`; the browser-facing `authorization_endpoint` stays on localhost |
| Mimoto refuses any non-HTTPS credential endpoint (`Credential endpoint must use HTTPS`, hard-coded) | Inji Certify's public identifier is now `https://certify-nginx` (`mosip_certify_domain_url`); certify-nginx also serves 443 with a certificate from the local CA; Mimoto trusts that CA via a patched `cacerts` |

The local CA, the `certify-nginx` certificate and the Mimoto trust store are built by
`infra/context-cache/build.sh`, alongside the W3C context cache.

---

## 5. Limits of this proof of concept

- **Sign-in is a stand-in.** ku-auth checks that the student exists and is active in KU's database and asks for a
  PIN, which in this POC is the student's synthetic birth year (`2007` for `KU-2025-SOE-0016`, `2002` for
  `KU-2020-SOS-0001` and `KU-2023-SOA-0006`). That is easy to guess, and the Issuer portal's own issuance path asks
  ku-auth for a token by student ID alone. Production uses KU single sign-on or MOSIP eSignet.
- **Browser storage is not a secure element.** A real wallet keeps keys in the phone's hardware keystore. Clearing site
  data deletes the wallet's credentials and key; credentials bound to the old key can then no longer be presented.
- **No selective disclosure yet.** A presentation carries the whole credential; the desk displays only its fields.
  SD-JWT credentials (supported by Inji Certify) are the Phase 3 answer.
- **The wallet does not verify the request's signature.** Inji Verify signs each request object (EdDSA); the wallet
  shows the verifier's id but does not check that signature. It also shows the verifier as KU's own DID, because
  Inji Verify rc.1 signs requests with the DID configured for it, which this POC set to KU's `did:web`.
- **Secure context needed.** WebCrypto keys work on `http://localhost` and on HTTPS. Opening the wallet over plain HTTP
  on another host shows a message instead.
- **Local addresses.** The wallet sends the student to `PUBLIC_AUTH_URL` (default `http://localhost:8088`) and opens
  requests from `PUBLIC_VERIFY_API_URL`. Publishing the wallet through the Cloudflare Tunnel needs those published
  too; that is not configured.
