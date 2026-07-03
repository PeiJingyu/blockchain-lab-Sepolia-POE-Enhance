#!/usr/bin/env bash
# install_dev.sh — create a venv, install the app in editable mode, init it.
set -e

cd "$(dirname "$0")/../python-client"

if [ ! -d .venv ]; then
    python3 -m venv .venv
fi
. .venv/bin/activate
pip install -U pip
pip install -e .
poe-app init

echo
echo "Install complete. Start the app with: scripts/run_app.sh"
