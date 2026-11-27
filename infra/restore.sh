#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BACKUP_DIR="${1:?Usage: ./restore.sh <backup_dir>}"

echo "Restoring Certify signing keys from $BACKUP_DIR/certify-keys.tar.gz ..."
docker run --rm -v infra_certify-keys:/keys -v "$(pwd)/$BACKUP_DIR":/backup alpine sh -c "rm -rf /keys/* && tar xzf /backup/certify-keys.tar.gz -C /keys"

echo "Restoring Postgres databases from $BACKUP_DIR/postgres_all.sql ..."
cat "$BACKUP_DIR/postgres_all.sql" | docker exec -i ku-postgres psql -U postgres

echo "Restore complete. Restarting certify..."
docker compose --env-file .env restart certify
