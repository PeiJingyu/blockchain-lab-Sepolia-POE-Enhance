"""
test_stage15_app_health.py — Stage 15 test suite (doctor / health checks)

Tests:
  1. Report structure
  2. Individual check behaviour (warnings for missing config)
  3. Readiness grading across configuration states
  4. No secret values in the report

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m proof_client.test_stage15_app_health
"""

import os
import sys
import tempfile
from unittest.mock import patch

# ══════════════════════════════════════════════════════════════════
# Test helpers
# ══════════════════════════════════════════════════════════════════

_passed = 0
_failed = 0


def ok(name: str, detail: str = ""):
    global _passed
    _passed += 1
    suffix = f" → {detail}" if detail else ""
    print(f"  ✅ {name}{suffix}")


def fail(name: str, err: str):
    global _failed
    _failed += 1
    print(f"  ❌ {name} → {err}")


def check(name: str, cond: bool, detail: str = ""):
    if cond:
        ok(name, detail)
    else:
        fail(name, detail or "assertion failed")


def section(title: str):
    print(f"\n{'━'*60}")
    print(f"  🩺 {title}")
    print(f"{'━'*60}")


_TEST_KEY = "0x" + "11" * 32  # throwaway key, never funded


def _clean_env(**extra) -> dict:
    """Environment with all chain-related variables stripped, plus extras."""
    drop = {"PRIVATE_KEY", "SEPOLIA_RPC_URL", "SEPOLIA_CONTRACT_ADDRESS",
            "DEFAULT_NETWORK", "RPC_URL", "CONTRACT_ADDRESS"}
    env = {k: v for k, v in os.environ.items() if k not in drop}
    env.update(extra)
    return env


def _names(report) -> str:
    return " | ".join(c["name"] for c in report["checks"])


# ══════════════════════════════════════════════════════════════════
# 1. Report structure
# ══════════════════════════════════════════════════════════════════


def test_report_structure():
    section("Report Structure")
    from proof_client.app_health import (
        READINESS_LEVELS,
        STATUS_FAIL,
        STATUS_OK,
        STATUS_WARN,
        run_doctor,
    )
    from proof_client.version import APP_VERSION

    report = run_doctor(check_rpc=False)
    check("T01 report has app_version", report["app_version"] == APP_VERSION)
    check("T02 report has checks list",
          isinstance(report["checks"], list) and len(report["checks"]) >= 10)
    check("T03 every check has name/status/detail",
          all({"name", "status", "detail"} <= set(c) for c in report["checks"]))
    check("T04 statuses restricted to ok/warn/fail",
          all(c["status"] in (STATUS_OK, STATUS_WARN, STATUS_FAIL)
              for c in report["checks"]))
    check("T05 readiness in defined levels",
          report["readiness"] in READINESS_LEVELS)
    check("T06 warnings count matches checks",
          report["warnings"] ==
          sum(1 for c in report["checks"] if c["status"] == "warn"))
    check("T07 failures count matches checks",
          report["failures"] ==
          sum(1 for c in report["checks"] if c["status"] == "fail"))
    check("T08 five readiness levels defined", len(READINESS_LEVELS) == 5)

    names = _names(report)
    for expected in ("Python version", "Required packages", "SQLite database",
                     "Networks directory", "Default network", "IPFS provider",
                     "PDF generation", "Foundry artifact",
                     "FastAPI app importable", "Evidence model docs"):
        check(f"T09 includes check: {expected}", expected in names)


# ══════════════════════════════════════════════════════════════════
# 2. Warning behaviour
# ══════════════════════════════════════════════════════════════════


def _find(report, name_part):
    for c in report["checks"]:
        if name_part in c["name"]:
            return c
    return None


def test_warnings():
    section("Warnings for Missing Configuration")
    from proof_client.app_health import run_doctor

    with patch.dict(os.environ, _clean_env(), clear=True):
        report = run_doctor(check_rpc=False)

        c = _find(report, "Private key")
        check("T10 missing PRIVATE_KEY reported", c is not None)
        check("T11 missing PRIVATE_KEY is a warning",
              c is not None and c["status"] == "warn")

        c = _find(report, "RPC URL")
        check("T12 missing RPC URL reported", c is not None)
        check("T13 missing RPC URL is a warning",
              c is not None and c["status"] == "warn")

        c = _find(report, "Contract address")
        check("T14 missing contract address is a warning",
              c is not None and c["status"] == "warn")

    with patch.dict(os.environ, _clean_env(DEFAULT_NETWORK="no_such_net"),
                    clear=True):
        report = run_doctor(check_rpc=False)
        c = _find(report, "Default network")
        check("T15 unknown default network fails",
              c is not None and c["status"] == "fail")
        check("T16 unknown default network → NOT_READY",
              report["readiness"] == "NOT_READY")

    with patch.dict(os.environ,
                    _clean_env(IPFS_PROVIDER="pinata"), clear=True):
        report = run_doctor(check_rpc=False)
        c = _find(report, "IPFS provider")
        check("T17 pinata without token is a warning",
              c is not None and c["status"] == "warn")

    with patch.dict(os.environ, _clean_env(PRIVATE_KEY="not-a-key"),
                    clear=True):
        report = run_doctor(check_rpc=False)
        c = _find(report, "Private key")
        check("T18 malformed PRIVATE_KEY fails",
              c is not None and c["status"] == "fail")


# ══════════════════════════════════════════════════════════════════
# 3. Readiness grading
# ══════════════════════════════════════════════════════════════════


def test_readiness_levels():
    section("Readiness Grading")
    from proof_client.app_health import run_doctor

    with tempfile.TemporaryDirectory() as tmp:
        base = {"POE_APP_HOME": tmp}

        with patch.dict(os.environ, _clean_env(**base), clear=True):
            check("T19 no RPC → READY_FOR_LOCAL_USE",
                  run_doctor()["readiness"] == "READY_FOR_LOCAL_USE")

        with patch.dict(os.environ, _clean_env(
                SEPOLIA_RPC_URL="https://rpc.example", **base), clear=True):
            check("T20 RPC only → READY_FOR_CHAIN_READ",
                  run_doctor()["readiness"] == "READY_FOR_CHAIN_READ")

        with patch.dict(os.environ, _clean_env(
                SEPOLIA_RPC_URL="https://rpc.example",
                PRIVATE_KEY=_TEST_KEY, **base), clear=True):
            check("T21 RPC + key, no contract → READY_FOR_CHAIN_READ",
                  run_doctor()["readiness"] == "READY_FOR_CHAIN_READ")

        with patch.dict(os.environ, _clean_env(
                SEPOLIA_RPC_URL="https://rpc.example",
                SEPOLIA_CONTRACT_ADDRESS="0x" + "22" * 20,
                PRIVATE_KEY=_TEST_KEY, **base), clear=True):
            report = run_doctor()
            artifact_ok = (_find(report, "Foundry artifact") or
                           {}).get("status") == "ok"
            expected = ("READY_FOR_DEPLOYMENT" if artifact_ok
                        else "READY_FOR_CHAIN_WRITE")
            check("T22 full write config → chain-write/deployment ready",
                  report["readiness"] == expected, report["readiness"])

        with patch.dict(os.environ, _clean_env(
                SEPOLIA_RPC_URL="https://rpc.example",
                SEPOLIA_CONTRACT_ADDRESS="0x" + "22" * 20,
                PRIVATE_KEY=_TEST_KEY,
                FOUNDRY_ARTIFACT_PATH="/nonexistent/artifact.json",
                **base), clear=True):
            check("T23 missing artifact caps at READY_FOR_CHAIN_WRITE",
                  run_doctor()["readiness"] == "READY_FOR_CHAIN_WRITE")


# ══════════════════════════════════════════════════════════════════
# 4. No secrets in report
# ══════════════════════════════════════════════════════════════════


def test_no_secrets():
    section("No Secrets in Report")
    import json as _json

    from proof_client.app_health import run_doctor

    secret_rpc = "https://eth-sepolia.example/v2/SUPERSECRETTOKEN"
    with patch.dict(os.environ, _clean_env(
            SEPOLIA_RPC_URL=secret_rpc, PRIVATE_KEY=_TEST_KEY), clear=True):
        blob = _json.dumps(run_doctor(check_rpc=False))
        check("T24 private key value never appears", _TEST_KEY not in blob)
        check("T25 RPC URL value never appears", secret_rpc not in blob)
        check("T26 RPC token never appears", "SUPERSECRETTOKEN" not in blob)
        check("T27 RPC reported as configured", "configured" in blob)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 15 Test Suite — App Health / Doctor               ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_report_structure()
    test_warnings()
    test_readiness_levels()
    test_no_secrets()

    total = _passed + _failed
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print(f"║  📊 Results: {_passed}/{total} passed, {_failed} failed")
    print("╚══════════════════════════════════════════════════════════╝")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
