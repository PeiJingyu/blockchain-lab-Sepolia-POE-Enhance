#!/usr/bin/env bash
# run_all_tests.sh — run every test suite (Stages 1–16) in order.
#
# Usage:  scripts/run_all_tests.sh
# Exits non-zero on the first failing suite.
set -e

cd "$(dirname "$0")/../python-client"

if [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
else
  PY="python3"
fi

export PYTHONPATH=.

SUITES=(
  proof_client.test_all
  proof_client.test_stage6
  proof_client.test_stage7
  proof_client.test_stage8
  proof_client.test_stage9
  api.test_stage10_api
  api.test_stage11_dashboard
  proof_client.test_stage12_networks
  api.test_stage12_networks_api
  proof_client.test_stage13_deployment
  proof_client.test_stage13_gas_cost
  proof_client.test_stage13_gas_study
  api.test_stage13_deployment_api
  api.test_stage13_gas_api
  api.test_stage13_dashboard
  proof_client.test_stage14_evidence_model
  proof_client.test_stage14_evidence_validator
  proof_client.test_stage14_verification_standard
  api.test_stage14_evidence_model_api
  api.test_stage14_dashboard
  proof_client.test_stage15_app_paths
  proof_client.test_stage15_app_config
  proof_client.test_stage15_app_health
  proof_client.test_stage15_backup_restore
  proof_client.test_stage15_app_cli
  api.test_stage15_system_api
  api.test_stage15_dashboard_system
  proof_client.test_stage16_release_metadata
  proof_client.test_stage16_backup_restore_hardening
  proof_client.test_stage16_security_review
  api.test_stage16_api_hardening
  api.test_stage16_dashboard_hardening
  proof_client.test_stage17_v1_release
)

for suite in "${SUITES[@]}"; do
  echo ""
  echo "════════════════════════════════════════════════════════════"
  echo "  Running: $suite"
  echo "════════════════════════════════════════════════════════════"
  "$PY" -m "$suite"
done

echo ""
echo "All tests passed."
