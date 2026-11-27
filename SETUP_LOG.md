# Setup Log — KU Verifiable Credential System (MOSIP Inji Stack)

All commands, architectural decisions, pinned versions, and issues encountered are logged here chronologically.

## Phase 0: Environment Check
- **WSL2**: WSL 3.0.5.0, Kernel 6.18.58.1-microsoft-standard-WSL2, Ubuntu 26.04.1 LTS.
- **.wslconfig**: Updated \C:\Users\ACER\.wslconfig\ to \memory=10GB\, \swap=8GB\, \processors=4\.
  - Observed inside Ubuntu: \Mem: 9.7Gi\, \Swap: 8.0Gi\, \CPUs: 4\.
- **Disk**: \955G\ available on \/\ in WSL2 (\188.73 GB\ free on Windows \C:\).
- **Docker**: Docker \29.9.3\, Docker Compose \5.7.1\.
- **Tools**: Python \3.14.4\, Git \2.53.0\.
- **Ports**: All WSL2 ports free. Windows host has \5432\ in use, so Docker Postgres will stay on the internal Docker network (or \5433\ if needed for debugging).

## Phase 1: Repository Inspection & Stock Injistack Setup
- Cloned official repositories into \~/inji-upstream/\ (\mosip/inji-certify\, \mosip/inji-verify\, \mosip/inji-web\, \mosip/mimoto\).
- **Pinned Image Versions** (from \inji-certify/docker-compose/docker-compose-injistack/docker-compose.yaml\ and \inji-verify/docker-compose/docker-compose.yml\):
  - \injistack/inji-certify-with-plugins:1.0.0-rc.1  - \injistack/mimoto:1.0.0-rc.1  - \injistack/inji-web:1.0.0-rc.1  - \injistackqa/inji-verify-service:1.0.0-rc.1  - \injistackqa/inji-verify-ui:1.0.x  - \postgres:15\ (injistack) / \postgres:13\ (inji-verify)
  - ginx:stable- **Authentication during issuance (stock)**:
  - Inji Web supports \Continue as guest\ (no Google OAuth needed).
  - Mimoto uses \uthorization_code\ flow against \https://esignet-mock.collab.mosip.net\ using \certs/oidckeystore.p12\ (\client_alias: wallet-demo-client\).
  - Inji Certify \1.0.0-rc.1\ also natively supports \urn:ietf:params:oauth:grant-type:pre-authorized_code\ (\POST /v1/certify/pre-authorized-data\) and W3C Bitstring Status List revocation (\POST /v1/certify/credentials/status\, \GET /v1/certify/credentials/status-list/{id}\), as well as \dc+sd-jwt\, \ldp_vc\, and \mso_mdoc\.

## Phase 1 Execution & Results
- **Synthetic Data Generator**: Created \data-generator/generate_ku_data.py\ generating 100 synthetic KU students (\KU-YYYY-SCHOOL-NNNN\) + 100 health cards + geometric avatars, including expired (\KU-2020-SOS-0001\), \unfit\ (\KU-2023-SOA-0006\), and missing-optional-field (\KU-2026-SOMED-0011\) edge cases.
- **did:web on GitHub Pages**: Created public repo \shimst/ku-vc\, exported live \did.json\ via \did-web/publish_did.py\, pushed to \gh-pages\, and verified \https://ashimst.github.io/ku-vc/did.json\ returns HTTP 200.
- **Image Tag Fix**: \injistackqa/inji-verify-service:1.0.0-rc.1\ from upstream compose was not on Docker Hub; used official \injistack/inji-verify-service:1.0.0-rc.1\ and \injistack/inji-verify-ui:1.0.0-rc.1\.
- **Keystore Fix**: Removed \:ro\ from \oidckeystore.p12\ mount so \ku-mimoto\ KeyManager can initialize keys.
- **Local Student Auth**: Built \uth-service/app.py\ (FastAPI RS256 OIDC mock on \:8088\) issuing tokens with \sub=<student_id>\ and \client_id=wallet-demo\.
- **POC Test Results (\	ests/poc_verify_loop.py\)**:
  - (a1) Valid \KUStudentIDCredential\: \SUCCESS  - (a2) Valid \KUStudentHealthCredential\: \SUCCESS  - (b) Tampered \ull_name\: \INVALID  - (c) Expired \KU-2020-SOS-0001\ (\alid_until: 2024-12-31\): \EXPIRED  - (d) Offline verification (outbound \shimst.github.io\ / \w3id.org\ blocked): \INVALID\ (documented in \KNOWN_LIMITATIONS.md\).
- **Memory Usage (\docker stats --no-stream\)**: Total across all 8 containers = ~1.86 GiB / 9.715 GiB (~19%).
