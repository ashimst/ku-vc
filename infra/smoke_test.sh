#!/usr/bin/env bash
# Quick health check of every KU-VC endpoint used in the demo. Prints one line per URL.
# Usage: ./smoke_test.sh        (exit code 1 if anything does not answer as expected, normally HTTP 200)
# Apache 2.0 License.
set -u
fail=0
check() {
  local name="$1" url="$2" want="${3:-200}" code auth=()
  # The Issuer portal requires a login: send its password (KU_ADMIN_PASSWORD, as in infra/.env)
  # to port 8501 only, unless the check expects to be refused.
  case "$url" in *:8501/*) [ "$want" = 200 ] && auth=(-H "X-Admin-Key: ${KU_ADMIN_PASSWORD:-ku-admin-2026}") ;; esac
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "${auth[@]}" "$url")
  if [ "$code" = "$want" ]; then printf '  \033[32mOK\033[0m   %-28s %s\n' "$name" "$url"
  else printf '  \033[31mFAIL\033[0m %-28s %s (HTTP %s)\n' "$name" "$url" "$code"; fail=1; fi
}
echo "KU-VC smoke test"
check "ku-auth"              http://127.0.0.1:8088/health
check "Inji Certify metadata" http://127.0.0.1:8090/v1/certify/.well-known/openid-credential-issuer
check "Certify via nginx"    http://127.0.0.1:8091/.well-known/openid-credential-issuer
check "Inji Verify UI"       http://127.0.0.1:3000/
check "Inji Web wallet"      http://127.0.0.1:3004/
check "Admin: sign-in page"  http://127.0.0.1:8501/login
check "Admin: login enforced" http://127.0.0.1:8501/api/metrics 401
check "Admin: dashboard"     http://127.0.0.1:8501/
check "Admin: students"      http://127.0.0.1:8501/students
check "Admin: student page"  http://127.0.0.1:8501/students/KU-2025-SOE-0016
check "Admin: new student"   http://127.0.0.1:8501/students/new
check "Admin: edit student"  http://127.0.0.1:8501/students/KU-2025-SOE-0016/edit
check "Admin: credentials"   http://127.0.0.1:8501/credentials
check "Admin: metrics API"   http://127.0.0.1:8501/api/metrics
check "Demo home"            http://127.0.0.1:8500/
check "Docs: guided tour"    http://127.0.0.1:8500/docs
check "Docs: architecture"   http://127.0.0.1:8500/docs/architecture
check "Student wallet"       http://127.0.0.1:8503/
check "Wallet: issuer API"   http://127.0.0.1:8503/api/issuer
check "Verifier: desks"      http://127.0.0.1:8502/
check "Verifier: stats API"  http://127.0.0.1:8502/api/stats
check "Admin: ledger API"    http://127.0.0.1:8501/api/issued
for v in library clinic employer sports-meet; do
  check "Verifier: $v" "http://127.0.0.1:8502/verify/$v"
done
exit $fail
