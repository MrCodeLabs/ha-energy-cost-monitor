#!/usr/bin/env bash
# Release rehearsal using the hosted runner and disposable HA storage.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
LAB=$(mktemp -d)
BROWSER_CONTAINER="ecm-marketplace-browser-$$"
cleanup() {
  docker rm -f "$BROWSER_CONTAINER" >/dev/null 2>&1 || true
  rm -rf -- "$LAB"
}
trap cleanup EXIT
IMAGE=${ECM_LAB_HA_IMAGE:-ghcr.io/home-assistant/home-assistant@sha256:c6c1ca9931036bf3a2c4cc088d8db25dfea3b33935a5ecc83c40349462e2f69e}
BASELINE=$1
CANDIDATE=$2

docker pull "$IMAGE"
mkdir "$LAB/upgrade" "$LAB/clean"

run_ha() {
  local config=$1
  shift
  local network=$1
  shift
  local options=()
  if [[ "$network" == bridge ]]; then
    options=(-e ECM_LAB_GITHUB_TOKEN)
  elif [[ "$network" == host ]]; then
    options=(--name "$BROWSER_CONTAINER" -e ECM_LAB_BROWSER=1)
  fi
  timeout 240 docker run --rm --user "$(id -u):$(id -g)" \
    --network "$network" --cpus 2 --memory 2g --pids-limit 256 \
    --cap-drop ALL --security-opt no-new-privileges --read-only \
    --tmpfs /tmp:rw,size=128m -e PYTHONDONTWRITEBYTECODE=1 -e ECM_LAB_BASELINE "${options[@]}" \
    -v "$ROOT:/repo:ro" -v "$LAB/$config:/config" \
    --entrypoint python "$IMAGE" "$@"
}

run_ha upgrade bridge /repo/lab/marketplace_package.py "$BASELINE"
ECM_LAB_BASELINE=1 run_ha upgrade none /repo/lab/ha_smoke.py create
run_ha upgrade bridge /repo/lab/marketplace_package.py "$CANDIDATE" /repo/custom_components/energy_cost_monitor
# HA binds only to runner loopback. The browser never reaches production.
run_ha upgrade host /repo/lab/ha_smoke.py restart &
restart_pid=$!
for ((attempt=0; attempt<75; attempt++)); do
  if [[ -s "$LAB/upgrade/browser-ticket.json" ]]; then break; fi
  kill -0 "$restart_pid" 2>/dev/null || { wait "$restart_pid"; exit 1; }
  sleep 1
done
test -s "$LAB/upgrade/browser-ticket.json"
timeout 70 node "$ROOT/lab/marketplace-browser.mjs" "$LAB/upgrade"
touch "$LAB/upgrade/browser-complete"
wait "$restart_pid"
run_ha clean bridge /repo/lab/marketplace_package.py "$CANDIDATE" /repo/custom_components/energy_cost_monitor
run_ha clean none /repo/lab/ha_smoke.py create
