"""
test_stage15_dashboard_system.py — Stage 15 dashboard test suite
(system / settings / backup / about pages)

Tests:
  1. /dashboard/system page
  2. /dashboard/settings page (secrets hidden)
  3. /dashboard/backup page + create/restore forms
  4. /dashboard/about page
  5. Navigation and local-only notice

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m api.test_stage15_dashboard_system
"""

import os
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore")

_TMP = tempfile.TemporaryDirectory()
os.environ["POE_APP_HOME"] = _TMP.name

from fastapi.testclient import TestClient  # noqa: E402
from api.main import app  # noqa: E402
from proof_client.version import APP_VERSION  # noqa: E402

client = TestClient(app)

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
    print(f"  🖥  {title}")
    print(f"{'━'*60}")


# ══════════════════════════════════════════════════════════════════
# 1. System page
# ══════════════════════════════════════════════════════════════════


def test_system_page():
    section("/dashboard/system")
    r = client.get("/dashboard/system")
    check("T01 page returns 200", r.status_code == 200)
    check("T02 renders HTML", "text/html" in r.headers["content-type"])
    check("T03 shows app version", f"v{APP_VERSION}" in r.text)
    check("T04 shows evidence model version", "Evidence Model v1.0" in r.text)
    check("T05 shows app home", _TMP.name in r.text)
    check("T06 shows SQLite status",
          "accessible" in r.text)
    check("T07 shows readiness badge", "READY" in r.text or "NOT_READY" in r.text)
    check("T08 shows health checks", "Health Checks" in r.text)
    check("T09 shows available networks", "sepolia" in r.text.lower())
    check("T10 shows local-only notice", "Local-only Notice" in r.text)
    check("T11 links to settings", "/dashboard/settings" in r.text)
    check("T12 links to backup", "/dashboard/backup" in r.text)
    check("T13 links to JSON API", "/system/status" in r.text)


# ══════════════════════════════════════════════════════════════════
# 2. Settings page
# ══════════════════════════════════════════════════════════════════


def test_settings_page():
    section("/dashboard/settings")
    r = client.get("/dashboard/settings")
    check("T14 page returns 200", r.status_code == 200)
    check("T15 read-only description shown", "Read-only" in r.text)
    check("T16 shows default network", "sepolia" in r.text.lower())
    check("T17 shows configured yes/no badges", "Configured:" in r.text)
    check("T18 lists networks table", "Chain ID" in r.text)
    check("T19 shows RPC configured column", "RPC configured" in r.text)
    check("T20 shows contract resolvable column",
          "Contract resolvable" in r.text)

    priv = os.getenv("PRIVATE_KEY", "")
    check("T21 private key value never rendered",
          not priv or priv not in r.text)
    rpc = os.getenv("SEPOLIA_RPC_URL", "") or os.getenv("RPC_URL", "")
    check("T22 RPC URL value never rendered", not rpc or rpc not in r.text)
    check("T23 shows local-only notice", "Local-only Notice" in r.text)


# ══════════════════════════════════════════════════════════════════
# 3. Backup page
# ══════════════════════════════════════════════════════════════════


def test_backup_page():
    section("/dashboard/backup")
    r = client.get("/dashboard/backup")
    check("T24 page returns 200", r.status_code == 200)
    check("T25 has create backup button", "Create Backup" in r.text)
    check("T26 explains secret exclusion", ".env" in r.text)

    r = client.post("/dashboard/backup/create")
    check("T27 create form returns 200", r.status_code == 200)
    check("T28 shows success message", "Backup created" in r.text)
    check("T29 new backup listed", "poe_backup_" in r.text)
    check("T30 restore checkbox present",
          "I understand this may overwrite local evidence data." in r.text)
    check("T31 download link present", "/download" in r.text)

    import re

    m = re.search(r"(poe_backup_\d{8}_\d{6}\.zip)", r.text)
    check("T32 backup name parseable from page", m is not None)
    name = m.group(1) if m else ""

    r = client.post("/dashboard/backup/restore",
                    data={"backup_name": name})
    check("T33 restore without checkbox returns page with error",
          r.status_code == 200 and "confirmation checkbox" in r.text)

    r = client.post("/dashboard/backup/restore",
                    data={"backup_name": name, "confirm": "1"})
    check("T34 restore with checkbox succeeds",
          r.status_code == 200 and "Restore completed" in r.text)

    r = client.post("/dashboard/backup/restore",
                    data={"backup_name": "../evil.zip", "confirm": "1"})
    check("T35 unsafe backup name rejected",
          r.status_code != 200 or "Error" in r.text)


# ══════════════════════════════════════════════════════════════════
# 4. About page
# ══════════════════════════════════════════════════════════════════


def test_about_page():
    section("/dashboard/about")
    r = client.get("/dashboard/about")
    check("T36 page returns 200", r.status_code == 200)
    check("T37 shows project name",
          "Proof-of-Existence Local Evidence App" in r.text)
    check("T38 shows version", f"v{APP_VERSION}" in r.text)
    check("T39 shows evidence model", "Evidence Model v1.0" in r.text)
    check("T40 shows verification standard",
          "Verification Standard v1.0" in r.text)
    check("T41 links to GitHub", "github.com" in r.text)
    check("T42 shows license", "License" in r.text)
    check("T43 shows local-only notice", "Local-only Notice" in r.text)


# ══════════════════════════════════════════════════════════════════
# 5. Navigation
# ══════════════════════════════════════════════════════════════════


def test_navigation():
    section("Navigation & Footer")
    r = client.get("/")
    check("T44 home returns 200", r.status_code == 200)
    check("T45 nav links to /dashboard/system",
          '/dashboard/system' in r.text)
    check("T46 footer warns local use only", "local use only" in r.text)
    check("T47 footer links to about", "/dashboard/about" in r.text)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 15 Test Suite — Dashboard System Pages            ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_system_page()
    test_settings_page()
    test_backup_page()
    test_about_page()
    test_navigation()

    total = _passed + _failed
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print(f"║  📊 Results: {_passed}/{total} passed, {_failed} failed")
    print("╚══════════════════════════════════════════════════════════╝")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
