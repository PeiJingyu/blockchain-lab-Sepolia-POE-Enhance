#!/usr/bin/env bash
# check_app.sh — run the full health check (doctor).
set -e

cd "$(dirname "$0")/../python-client"
. .venv/bin/activate

if command -v poe-app >/dev/null 2>&1; then
    poe-app doctor "$@"
else
    PYTHONPATH=. python -m proof_client.app doctor "$@"
fi
