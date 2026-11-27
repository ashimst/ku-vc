#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BACKUP_DIR="${1:-./backups/$(date +%Y%m%d_%H%M%S)}"
mkdir -p "$BACKUP_DIR"

echo "Backing up Postgres databases to $BACKUP_DIR/postgres_all.sql ..."
docker exec ku-postgres pg_dumpall -U postgres > "$BACKUP_DIR/postgres_all.sql"

echo "Backing up Certify signing keys volume to $BACKUP_DIR/certify-keys.tar.gz ..."
docker run --rm -v infra_certify-keys:/keys:ro -v "$(pwd)/$BACKUP_DIR":/backup alpine tar czf /backup/certify-keys.tar.gz -C /keys .

echo "Backup complete: $BACKUP_DIR"
ls -lh "$BACKUP_DIR"
