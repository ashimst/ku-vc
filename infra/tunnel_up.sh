#!/usr/bin/env bash
# Start zero-budget Cloudflare Quick Tunnels for public-facing KU-VC services.
# NEVER exposes Admin Portal (8501), Certify direct (8090), Mimoto (8099), Postgres, or Redis.
# Apache 2.0 License
set -euo pipefail
cd "$(dirname "$0")"

TDIR="/tmp/ku-tunnels"
mkdir -p "$TDIR"
[ -f .env.local.bak ] || cp .env .env.local.bak

start_tunnel() {
  local name="$1" port="$2"
  local log="$TDIR/${name}.log"
  local pidf="$TDIR/${name}.pid"
  if [ -f "$pidf" ] && kill -0 "$(cat "$pidf")" 2>/dev/null; then
    return
  fi
  rm -f "$log"
  nohup cloudflared tunnel --no-autoupdate --url "http://127.0.0.1:${port}" >"$log" 2>&1 &
  echo $! >"$pidf"
}

wait_url() {
  local name="$1"
  local log="$TDIR/${name}.log"
  for _ in $(seq 1 40); do
    if url=$(grep -oE 'https://[a-zA-Z0-9-]+\.trycloudflare\.com' "$log" 2>/dev/null | head -n1) && [ -n "$url" ]; then
      echo "$url"
      return 0
    fi
    sleep 0.5
  done
  echo "ERROR: timed out waiting for $name tunnel URL" >&2
  return 1
}

echo "Starting Cloudflare Quick Tunnels..."
start_tunnel demo_home 8500
start_tunnel verifier_pages 8502
start_tunnel student_wallet 8503
start_tunnel ku_auth 8088
start_tunnel verify_service 8080
start_tunnel verify_ui 3000
start_tunnel certify_nginx 8091

URL_HOME=$(wait_url demo_home)
URL_VERIFIER=$(wait_url verifier_pages)
URL_WALLET=$(wait_url student_wallet)
URL_AUTH=$(wait_url ku_auth)
URL_VERIFY_API=$(wait_url verify_service)
URL_VERIFY_UI=$(wait_url verify_ui)
URL_CERTIFY=$(wait_url certify_nginx)

python3 - <<PY
from pathlib import Path
p = Path(".env")
lines = [l for l in p.read_text().splitlines() if not l.startswith((
    "PUBLIC_HOME_URL=", "PUBLIC_VERIFIER_URL=", "PUBLIC_VERIFIER_PAGES_URL=",
    "PUBLIC_WALLET_URL=", "PUBLIC_AUTH_URL=", "PUBLIC_VERIFY_API_URL=",
    "PUBLIC_VERIFY_URL=", "PUBLIC_VERIFY_UI_URL=", "PUBLIC_CERTIFY_URL=",
))]
lines += [
    f"PUBLIC_HOME_URL=${URL_HOME}",
    f"PUBLIC_VERIFIER_URL=${URL_VERIFIER}",
    f"PUBLIC_VERIFIER_PAGES_URL=${URL_VERIFIER}",
    f"PUBLIC_WALLET_URL=${URL_WALLET}",
    f"PUBLIC_AUTH_URL=${URL_AUTH}",
    f"PUBLIC_VERIFY_API_URL=${URL_VERIFY_API}",
    f"PUBLIC_VERIFY_URL=${URL_VERIFY_UI}",
    f"PUBLIC_VERIFY_UI_URL=${URL_VERIFY_UI}",
    f"PUBLIC_CERTIFY_URL=${URL_CERTIFY}",
]
p.write_text("\n".join(lines) + "\n")
PY

echo "Updating containers with public tunnel URLs..."
docker compose --env-file .env --profile all up -d demo-home verifier-pages student-wallet verify-service >/dev/null

echo ""
echo "=== Public Cloudflare Tunnel URLs (Admin Portal :8501 remains localhost-only) ==="
echo "  Demo Home      : $URL_HOME"
echo "  Verifier Desks : $URL_VERIFIER"
echo "  Student Wallet : $URL_WALLET"
echo "  KU Auth        : $URL_AUTH"
echo "  Inji Verify UI : $URL_VERIFY_UI"
echo "  Inji Verify API: $URL_VERIFY_API"
echo "  Inji Certify   : $URL_CERTIFY"
