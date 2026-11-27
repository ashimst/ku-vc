#!/usr/bin/env bash
# Start the KU-VC stack and wait until it is demo-ready.
#   ./start.sh            # everything (profile "all")
#   ./start.sh verify     # core + Inji Verify only
# --force-recreate re-attaches single-file bind mounts (config files edited on the
# host get a new inode, which Docker Desktop cannot follow). Data lives in named
# volumes (Postgres, signing keys), so recreating containers loses nothing.
# Apache 2.0 License.
set -euo pipefail
cd "$(dirname "$0")"
PROFILE="${1:-all}"
echo "Starting KU-VC stack (profile: $PROFILE)…"
# Python image (cached; rebuilds only when requirements.txt or the Dockerfile change)
docker compose --env-file .env build ku-auth >/dev/null
# Local context cache, CA and truststores: generated per machine (not in git), so build them when any piece is missing.
need_ctx=0
for f in truststore/mimoto-cacerts truststore/certify-cacerts truststore/verify-cacerts \
         certs/ku-local-ca.key certs/www.w3.org.key certs/www.w3.org.pem certs/certify-nginx.key certs/certify-nginx.pem \
         ashimst.github.io/ku-vc/ku_logo.png; do
  [ -s "context-cache/$f" ] || need_ctx=1
done
[ "$need_ctx" = 0 ] || bash ./context-cache/build.sh
docker compose --env-file .env --profile "$PROFILE" up -d --force-recreate --remove-orphans
set -a; . ./.env; set +a
bash ./migrate.sh                             # existing volumes: bring schema up to date

echo -n "Waiting for Inji Certify "
for _ in $(seq 1 60); do
  if curl -sf -o /dev/null http://127.0.0.1:8090/v1/certify/.well-known/openid-credential-issuer; then break; fi
  echo -n "."; sleep 5
done
echo
docker restart ku-certify-nginx >/dev/null   # nginx caches Certify's container IP at startup

./smoke_test.sh || { echo "Some endpoints are not ready yet — re-run ./smoke_test.sh in a minute."; exit 1; }

cat <<'EOF'

KU-VC is ready.  Demo URLs (all bound to 127.0.0.1):
  Demo home + documentation ............ http://localhost:8500   <- start here
  Issuer portal (KU, this laptop only) .. http://localhost:8501
  Verifier desks (EN + नेपाली) .......... http://localhost:8502
  Student wallet ........................ http://localhost:8503
  Inji Verify UI (MOSIP) ................ http://localhost:3000
  Inji Web wallet (MOSIP) ............... http://localhost:3004
  Inji Certify issuer metadata .......... http://localhost:8091/.well-known/openid-credential-issuer
  ku-auth (mock student login) .......... http://localhost:8088/authorize
Presentation script: DEMO.md
EOF
