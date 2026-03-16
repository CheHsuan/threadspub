#!/bin/bash
# Store secrets in macOS Keychain. Run once on each new machine.

_set() {
  security add-generic-password -s "threadspub" -a "$1" -w "$2" -U
  echo "  ✓ $1"
}

echo "Setting up threadspub secrets in macOS Keychain..."

read -rp "THREADS_ACCESS_TOKEN: " token
read -rp "THREADS_USER_ID: " user_id
read -rp "VAULT_HOST_PATH (e.g. /Users/you/Documents/MyVault): " vault_path

_set THREADS_ACCESS_TOKEN "$token"
_set THREADS_USER_ID "$user_id"
_set VAULT_HOST_PATH "$vault_path"

echo "Done. Run ./run.sh up -d to start."
