#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

ROOT=/opt/smartbooking
if [[ ! ${SSH_ORIGINAL_COMMAND:-} =~ ^deploy\ ([0-9a-f]{40})\ ([0-9a-f]{64})$ ]]; then
    echo "Expected: deploy <commit SHA> <archive SHA-256>" >&2
    exit 2
fi
release=${BASH_REMATCH[1]}
expected=${BASH_REMATCH[2]}
archive=$(mktemp "$ROOT/incoming/package.XXXXXX")
trap 'rm -f -- "$archive"' EXIT
head -c 20971521 > "$archive"
if [[ $(stat -c '%s' "$archive") -gt 20971520 ]]; then
    echo "Release archive exceeds 20 MiB" >&2
    exit 2
fi
printf '%s  %s\n' "$expected" "$archive" | sha256sum --check --status
exec 9>"$ROOT/deploy.lock"
flock -w 120 9
checkout="$ROOT/releases/$release"
if [[ ! -d $checkout ]]; then
    staging=$(mktemp -d "$ROOT/releases/staging.XXXXXX")
    tar --extract --gzip --file "$archive" --directory "$staging" --no-same-owner --no-same-permissions
    test -f "$staging/compose.production.yaml"
    mv -T -- "$staging" "$checkout"
fi
"$ROOT/bin/activate-release.sh" "$release" --build
