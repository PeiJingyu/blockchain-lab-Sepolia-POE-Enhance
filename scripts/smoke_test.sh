#!/usr/bin/env bash
# smoke_test.sh — fast critical-path check (not the full test suite).
#
# Verifies in an isolated POE_APP_HOME that:
#   - poe-app init / version / doctor run
#   - the version module and FastAPI app import
#   - the example evidence files validate against Evidence Schema v1.0
set -e

cd "$(dirname "$0")/../python-client"

if [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
else
  PY="python3"
fi

export PYTHONPATH=.
export POE_APP_HOME="$(mktemp -d)"
trap 'rm -rf "$POE_APP_HOME"' EXIT

echo "── poe-app init ──────────────────────────────────────────────"
"$PY" -m proof_client.app_cli init

echo "── poe-app version ───────────────────────────────────────────"
"$PY" -m proof_client.app_cli version

echo "── poe-app doctor ────────────────────────────────────────────"
"$PY" -m proof_client.app_cli doctor || true

echo "── import checks ─────────────────────────────────────────────"
"$PY" - <<'PY'
from proof_client.version import APP_VERSION, version_info
print("Version:", APP_VERSION)
assert version_info()["app_version"] == APP_VERSION

from api.main import app
paths = set(app.openapi()["paths"])
for required in ("/", "/health", "/system/version", "/dashboard/system"):
    assert required in paths, f"missing route: {required}"
print("FastAPI app import ok —", len(paths), "documented paths")
PY

echo "── example evidence validation ───────────────────────────────"
"$PY" -m proof_client.validate_evidence \
  ../examples/single_file/evidence.example.json \
  ../examples/merkle_batch/batch_evidence.example.json \
  ../examples/encrypted_ipfs/evidence.example.json \
  ../examples/deployment/deployment_record.example.json \
  ../examples/gas_study/gas_study.example.json

echo ""
echo "Smoke test completed."
