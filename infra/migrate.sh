#!/usr/bin/env bash
# Bring an EXISTING Postgres volume up to the current KU-VC schema. Safe to run repeatedly;
# start.sh runs it on every start. (A fresh volume gets all of this from the init scripts.)
#
#   * KU tables (CREATE ... IF NOT EXISTS), incl. ku_settings
#   * verifier-owned database ku_verifier + login (06_ku_verifier_db.sh)
#   * Inji Verify vp_submission columns for OpenID4VP (verify_schema_fix.sql)
#   * one-off: move rows from the old certify.verify_logs into ku_verifier, then drop it
#   * one-off: drop ku_issued_credentials.channel (superseded by Inji Certify's ledger)
# Apache 2.0 License.
set -euo pipefail
cd "$(dirname "$0")"
PG="docker exec -i -e PGOPTIONS=-cclient_min_messages=warning ku-postgres psql -v ON_ERROR_STOP=1 -q -U ${POSTGRES_USER:-postgres}"

for _ in $(seq 1 30); do docker exec ku-postgres pg_isready -U postgres -q && break; sleep 2; done

$PG -d inji_certify < config/ku_tables.sql >/dev/null
$PG -d inji_verify < config/verify_schema_fix.sql >/dev/null          # OpenID4VP columns (rc.1 drift)
docker exec -e PGOPTIONS=-cclient_min_messages=warning -e VERIFIER_DB_PASSWORD="${VERIFIER_DB_PASSWORD:-ku_verifier_local}" ku-postgres \
  bash -c "$(cat config/06_ku_verifier_db.sh)" >/dev/null

if [ "$($PG -d inji_certify -tAc "SELECT to_regclass('certify.verify_logs') IS NOT NULL")" = "t" ]; then
  echo "Moving the old verification log into the verifier's own database…"
  $PG -d inji_certify -c "\copy (SELECT \"timestamp\", credential_type, page, result, duration_ms FROM certify.verify_logs ORDER BY id) TO STDOUT" \
    | $PG -d ku_verifier -c "\copy verify_logs (\"timestamp\", credential_type, page, result, duration_ms) FROM STDIN"
  $PG -d inji_certify -c "DROP TABLE certify.verify_logs"
fi
$PG -d inji_certify -c "ALTER TABLE certify.ku_issued_credentials DROP COLUMN IF EXISTS channel" >/dev/null
echo "Database schema up to date."
