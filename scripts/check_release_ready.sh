#!/usr/bin/env bash
# check_release_ready.sh — pre-release repository readiness check.
#
# Verifies release docs exist, release scripts are executable, no secrets
# are tracked, versions are consistent, and the working tree is clean.
set -e

cd "$(dirname "$0")/.."

FAILED=0

req_file() {
  if [ -f "$1" ]; then
    echo "[OK]   $1"
  else
    echo "[FAIL] missing file: $1"
    FAILED=1
  fi
}

req_exec() {
  if [ -x "$1" ]; then
    echo "[OK]   $1 (executable)"
  else
    echo "[FAIL] missing or not executable: $1"
    FAILED=1
  fi
}

echo "Checking release readiness..."
echo ""
echo "── Required documents ────────────────────────────────────────"
req_file LICENSE
req_file MAINTENANCE.md
req_file CHANGELOG.md
req_file RELEASE_CHECKLIST.md
req_file SECURITY.md
req_file INSTALL.md
req_file QUICKSTART.md
req_file ARCHITECTURE.md
req_file ROADMAP.md
req_file docs/v1_scope.md
req_file examples/README.md

echo ""
echo "── Release scripts ───────────────────────────────────────────"
req_exec scripts/run_all_tests.sh
req_exec scripts/smoke_test.sh
req_exec scripts/check_release_ready.sh
req_file scripts/check_versions.py
req_file scripts/check_doc_links.py

echo ""
echo "── Documentation links ───────────────────────────────────────"
if [ -x "python-client/.venv/bin/python" ]; then
  DOCPY="python-client/.venv/bin/python"
else
  DOCPY="python3"
fi
"$DOCPY" scripts/check_doc_links.py || FAILED=1

echo ""
echo "── Secret tracking checks ────────────────────────────────────"
if git ls-files | grep -E '(^|/)\.env$' >/dev/null; then
  echo "[FAIL] a .env file is tracked by git"
  FAILED=1
else
  echo "[OK]   no .env file tracked by git"
fi

# Look for 64-hex private keys assigned to a key-like variable in tracked files
# (excludes docs that legitimately show PRIVATE_KEY=<placeholder> patterns).
if git grep -I -nE "(PRIVATE_KEY|private_key)['\"]?\s*[:=]\s*['\"]?0x?[0-9a-fA-F]{64}" \
    -- ':!*.md' ':!*.lock' 2>/dev/null; then
  echo "[FAIL] possible hard-coded private key found (see matches above)"
  FAILED=1
else
  echo "[OK]   no hard-coded private key pattern in tracked files"
fi

if grep -RInE "0x[0-9a-fA-F]{64}" examples/ | grep -vE "(file_hash|merkle_root|merkle://|tx_hash|transaction_hash|hash\"|abababab|11111111|22222222)" >/dev/null; then
  echo "[WARN] unexpected 64-hex value in examples/ — confirm it is not a key"
else
  echo "[OK]   examples contain no unexpected 64-hex secrets"
fi

echo ""
echo "── Version consistency ───────────────────────────────────────"
if [ -x "python-client/.venv/bin/python" ]; then
  PY="python-client/.venv/bin/python"
else
  PY="python3"
fi
"$PY" scripts/check_versions.py || FAILED=1

echo ""
echo "── Git status ────────────────────────────────────────────────"
if git status --porcelain | grep -q .; then
  echo "[WARN] git working tree is not clean:"
  git status --short
else
  echo "[OK]   git working tree clean"
fi

echo ""
if [ "$FAILED" -ne 0 ]; then
  echo "Release readiness check FAILED."
  exit 1
fi
echo "Release readiness check completed."
