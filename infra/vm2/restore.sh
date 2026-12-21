#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
input=${1:?Provide an absolute path to a SmartBooking backup}
target=${2:?Provide the name of a new smartbooking_restore_* database}
[[ $input == /* && $target =~ ^smartbooking_restore_[a-z0-9_]{1,35}$ ]]
name=$(basename -- "$input")
[[ $name =~ ^smartbooking-[0-9]{8}T[0-9]{6}Z\.dump$ ]]
cd -- "$(dirname -- "$input")"
read -r expected recorded < "$name.sha256"
[[ $recorded == "$name" && $expected =~ ^[0-9a-f]{64}$ ]]
printf '%s  %s\n' "$expected" "$name" | sha256sum --check --strict
pg_restore --list "$name" >/dev/null
createdb --owner=sb_owner "$target"
psql -X --set=ON_ERROR_STOP=1 --dbname=postgres --command="REVOKE ALL ON DATABASE \"$target\" FROM PUBLIC"
pg_restore --exit-on-error --single-transaction --no-owner --no-acl --role=sb_owner --dbname="$target" "$name"
psql -X --set=ON_ERROR_STOP=1 --dbname="$target" \
    --command='SELECT version_num FROM alembic_version' --command='SELECT count(*) AS businesses FROM business'
echo "Restore verified in $target"
