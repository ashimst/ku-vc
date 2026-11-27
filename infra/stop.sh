#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
echo "Stopping KU-VC Inji stack..."
docker compose --env-file .env --profile all down
