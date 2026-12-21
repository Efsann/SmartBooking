#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
ROOT=/opt/smartbooking
release=${1:?Provide a 40-character release SHA}
mode=${2:---rollback}
[[ $release =~ ^[0-9a-f]{40}$ && ( $mode == --build || $mode == --rollback ) ]]
checkout="$ROOT/releases/$release"
test -f "$checkout/compose.production.yaml"
export RELEASE_TAG=$release SMARTBOOKING_STATE_DIR="$ROOT/state"
compose=(docker compose --project-directory "$checkout" --env-file "$ROOT/state/deploy.env" -f "$checkout/compose.production.yaml")
if [[ -f "$ROOT/state/compose.public.yaml" ]]; then
    compose+=(-f "$ROOT/state/compose.public.yaml")
fi

if [[ $mode == --build ]]; then
    "${compose[@]}" build --pull api web
    "${compose[@]}" --profile ops run --rm --no-deps migrate
else
    docker image inspect "smartbooking-api:$release" "smartbooking-web:$release" >/dev/null
fi

verify_origin() {
    curl --fail --silent --show-error --max-time 5 http://127.0.0.1:8080/api/ready >/dev/null
}

previous=$(readlink "$ROOT/current" || true)
if ! "${compose[@]}" up -d --no-build --wait --wait-timeout 180 || ! verify_origin; then
    echo "Release failed. Checking whether the prior image supports the migrated schema." >&2
    if [[ $mode == --build && $previous == "$ROOT"/releases/* && $previous != "$checkout" ]]; then
        old=${previous##*/}
        if "$ROOT/bin/activate-release.sh" "$old" --rollback; then
            echo "Prior release restored" >&2
        else
            echo "Prior release is incompatible or unhealthy. Follow the recovery runbook." >&2
        fi
    fi
    exit 1
fi

link="$ROOT/current.next"
ln -sfn -- "$checkout" "$link"
mv -Tf -- "$link" "$ROOT/current"
echo "Ready release $release"
