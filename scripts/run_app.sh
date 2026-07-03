#!/usr/bin/env bash
# run_app.sh — start the local FastAPI + dashboard service.
set -e

cd "$(dirname "$0")/../python-client"
. .venv/bin/activate

if command -v poe-app >/dev/null 2>&1; then
    poe-app run "$@"
else
    PYTHONPATH=. python -m proof_client.app run "$@"
fi
