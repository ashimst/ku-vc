#!/usr/bin/env bash
# Verifier-owned database (separation of concerns).
#
# The verifier desks are a different organisation from the issuer: they get their own
# database (ku_verifier) and their own login (ku_verifier), with NO access to KU's tables.
# They store only an anonymous log: time, desk, credential type, result, duration.
#
# Runs once on a fresh Postgres volume (docker-entrypoint-initdb.d). To apply on an existing
# volume:  docker exec -e VERIFIER_DB_PASSWORD=... ku-postgres bash /docker-entrypoint-initdb.d/06-ku_verifier_db.sh
# Apache 2.0 License.
set -euo pipefail
PW="${VERIFIER_DB_PASSWORD:-ku_verifier_local}"

psql -v ON_ERROR_STOP=1 -U "${POSTGRES_USER:-postgres}" -d postgres <<SQL
DO \$\$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'ku_verifier') THEN
    CREATE ROLE ku_verifier LOGIN PASSWORD '${PW}';
  END IF;
END \$\$;
SQL

if ! psql -U "${POSTGRES_USER:-postgres}" -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='ku_verifier'" | grep -q 1; then
  psql -v ON_ERROR_STOP=1 -U "${POSTGRES_USER:-postgres}" -d postgres -c "CREATE DATABASE ku_verifier OWNER ku_verifier"
fi

# The verifier login must not reach the issuer's (or any MOSIP) database at all.
# (All MOSIP services connect as the superuser, so revoking PUBLIC CONNECT does not affect them.)
for db in inji_certify inji_mimoto inji_verify; do
  psql -v ON_ERROR_STOP=1 -U "${POSTGRES_USER:-postgres}" -d postgres \
    -c "REVOKE CONNECT ON DATABASE ${db} FROM PUBLIC" -c "REVOKE CONNECT ON DATABASE ${db} FROM ku_verifier"
done

psql -v ON_ERROR_STOP=1 -U ku_verifier -d ku_verifier <<'SQL'
-- Deliberately holds NO student identifiers or claims (data minimisation).
CREATE TABLE IF NOT EXISTS verify_logs (
    id               BIGSERIAL    PRIMARY KEY,
    "timestamp"      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    credential_type  VARCHAR(64)  NOT NULL,
    page             VARCHAR(32)  NOT NULL,
    result           VARCHAR(32)  NOT NULL,
    duration_ms      INTEGER      NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_verify_logs_ts ON verify_logs ("timestamp");
SQL
echo "ku_verifier database ready"
