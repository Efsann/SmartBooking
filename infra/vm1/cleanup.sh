#!/usr/bin/env bash
set -Eeuo pipefail
ROOT=/opt/smartbooking
checkout=$(readlink -f "$ROOT/current")
export RELEASE_TAG=${checkout##*/} SMARTBOOKING_STATE_DIR="$ROOT/state"
docker compose --project-directory "$checkout" --env-file "$ROOT/state/deploy.env" -f "$checkout/compose.production.yaml" exec -T api python -m app.cli cleanup
