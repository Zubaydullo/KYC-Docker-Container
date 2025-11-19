#!/bin/sh
set -euo pipefail
# Startup license validation
echo "[entrypoint] validating license..."
if ! /app/license_agent.py validate /app/license.json; then
  echo "[entrypoint] license validation failed -> exiting"
  exit 1
fi
echo "[entrypoint] license OK. Decrypting secrets..."

if [ -z "${LICENSE_SECRET:-}" ]; then
  echo "[entrypoint] LICENSE_SECRET not set -> cannot decrypt secrets" >&2
  exit 1
fi

# decrypt secrets.enc to /app/secrets.env
openssl enc -d -aes-256-cbc -pbkdf2 -in /app/secrets.enc -out /app/secrets.env -pass pass:"${LICENSE_SECRET}"

# export secrets to env
set -a
. /app/secrets.env
set +a

# start runtime checker in background
/app/runtime-checker.sh &

echo "[entrypoint] starting product-service"
/app/product-service &
# wait on product-service (PID 1 needs to wait)
wait %1
