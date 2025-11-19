#!/bin/sh
set -euo pipefail
INTERVAL="${LICENSE_CHECK_INTERVAL:-30}"
echo "[runtime-checker] starting; interval=${INTERVAL}s"
while true; do
  sleep "${INTERVAL}"
  echo "[runtime-checker] running license check..."
  if ! /app/license_agent.py validate /app/license.json; then
    echo "[runtime-checker] license check failed -> signaling product to stop"
    # send TERM to product-service (best-effort)
    pkill -f /app/product-service || true
    # then exit so the container stops if entrypoint waits on product-service
    exit 1
  fi
done
