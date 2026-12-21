#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
directory=${1:-/var/backups/smartbooking}
mkdir -p -- "$directory"
cd -- "$directory"
exec 9>.backup.lock
flock -n 9
name="smartbooking-$(date -u +%Y%m%dT%H%M%SZ).dump"
temp=$(mktemp .pending-backup.XXXXXX)
trap 'rm -f -- "$temp" "$temp.sha256"' EXIT
pg_dump --dbname=smartbooking --format=custom --no-owner --no-acl --file="$temp"
pg_restore --list "$temp" >/dev/null
digest=$(sha256sum "$temp" | cut -d ' ' -f 1)
printf '%s  %s\n' "$digest" "$name" > "$temp.sha256"
mv -- "$temp" "$name"
mv -- "$temp.sha256" "$name.sha256"
find . -maxdepth 1 -type f \( -name 'smartbooking-*.dump' -o -name 'smartbooking-*.dump.sha256' \) -mtime +14 -delete
printf 'Backup created: %s/%s\n' "$directory" "$name"
