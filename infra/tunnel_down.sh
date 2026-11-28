#!/usr/bin/env bash
# Stop Cloudflare Quick Tunnels and restore localhost URLs in infra/.env.
set -euo pipefail
cd "$(dirname "$0")"

TDIR="/tmp/ku-tunnels"
if [ -d "$TDIR" ]; then
  for pidf in "$TDIR"/*.pid; do
    [ -f "$pidf" ] || continue
    pid=$(cat "$pidf")
    kill "$pid" 2>/dev/null || true
    rm -f "$pidf"
  done
fi

if [ -f .env.local.bak ]; then
  mv .env.local.bak .env
fi

docker compose --env-file .env --profile all up -d demo-home verifier-pages student-wallet verify-service >/dev/null
echo "Cloudflare Tunnels stopped and localhost .env restored."
