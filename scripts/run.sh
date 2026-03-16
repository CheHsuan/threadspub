#!/bin/bash
# Load secrets from macOS Keychain and run docker compose.
# Usage:
#   ./run.sh up -d
#   DRY_RUN=true ./run.sh up -d
#   ./run.sh down
#   ./run.sh logs -f web

_get() { security find-generic-password -s "threadspub" -a "$1" -w 2>/dev/null; }

export THREADS_ACCESS_TOKEN=$(_get THREADS_ACCESS_TOKEN)
export THREADS_USER_ID=$(_get THREADS_USER_ID)
export VAULT_HOST_PATH=$(_get VAULT_HOST_PATH)

if [[ -z "$THREADS_ACCESS_TOKEN" || -z "$THREADS_USER_ID" || -z "$VAULT_HOST_PATH" ]]; then
  echo "Error: missing secrets in Keychain. Run setup-secrets.sh first." >&2
  exit 1
fi

docker compose "$@"
