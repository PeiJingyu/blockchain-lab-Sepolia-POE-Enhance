"""
test_stage15_system_api.py — Stage 15 test suite (system API)

Tests:
  1. GET  /system/status
  2. GET  /system/version
  3. GET  /system/paths
  4. GET  /system/doctor
  5. POST /system/backup + GET /system/backups + download
  6. POST /system/restore confirmation guard
  7. Backup name validation (traversal protection)
  8. No secrets in any system response

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m api.test_stage15_system_api
"""

import json
import os
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore")

# Isolate the app home BEFORE importing the app so backups land in a
# temporary directory instead of the user's real ~/.poe-app.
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
    print(f"  🌐 {title}")
    print(f"{'━'*60}")


# ══════════════════════════════════════════════════════════════════
# 1. /system/status
# ══════════════════════════════════════════════════════════════════


def test_status():
    section("GET /system/status")
    r = client.get("/system/status")
    check("T01 returns 200", r.status_code == 200)
    j = r.json()
    check("T02 status ok", j.get("status") == "ok")
    check("T03 app_version matches version.py", j.get("app_version") == APP_VERSION)
    check("T04 evidence_model_version is 1.0",
          j.get("evidence_model_version") == "1.0")
    check("T05 schema_version is 1.0", j.get("schema_version") == "1.0")
    check("T06 has default_network", "default_network" in j)
    check("T07 has app_home", j.get("app_home") == _TMP.name)
    check("T08 database_accessible is bool",
          isinstance(j.get("database_accessible"), bool))
    check("T09 dashboard_enabled true", j.get("dashboard_enabled") is True)
    check("T10 carries local-only notice",
          "public internet" in j.get("local_only_notice", ""))


# ══════════════════════════════════════════════════════════════════
# 2. /system/version
# ══════════════════════════════════════════════════════════════════


def test_version():
    section("GET /system/version")
    r = client.get("/system/version")
    check("T11 returns 200", r.status_code == 200)
    j = r.json()
    check("T12 app_version matches version.py", j.get("app_version") == APP_VERSION)
    check("T13 app_name present",
          j.get("app_name") == "Proof-of-Existence Local Evidence App")
    check("T14 verification_standard_version 1.0",
          j.get("verification_standard_version") == "1.0")

    from proof_client.version import version_info

    check("T15 matches version_info() exactly",
          all(j.get(k) == v for k, v in version_info().items()))


# ══════════════════════════════════════════════════════════════════
# 3. /system/paths
# ══════════════════════════════════════════════════════════════════


def test_paths():
    section("GET /system/paths")
    r = client.get("/system/paths")
    check("T16 returns 200", r.status_code == 200)
    paths = r.json().get("paths", {})
    for key in ("app_home", "evidence_dir", "packages_dir", "reports_dir",
                "database_path", "backups_dir", "networks_dir"):
        check(f"T17 paths has {key}", key in paths)
    check("T18 app_home matches POE_APP_HOME", paths["app_home"] == _TMP.name)


# ══════════════════════════════════════════════════════════════════
# 4. /system/doctor
# ══════════════════════════════════════════════════════════════════


def test_doctor():
    section("GET /system/doctor")
    r = client.get("/system/doctor")
    check("T19 returns 200", r.status_code == 200)
    j = r.json()
    check("T20 has checks list",
          isinstance(j.get("checks"), list) and len(j["checks"]) >= 10)
    check("T21 has readiness", j.get("readiness") in (
        "NOT_READY", "READY_FOR_LOCAL_USE", "READY_FOR_CHAIN_READ",
        "READY_FOR_CHAIN_WRITE", "READY_FOR_DEPLOYMENT"))
    check("T22 has warnings/failures counters",
          isinstance(j.get("warnings"), int) and isinstance(j.get("failures"), int))
    check("T23 checks carry name/status/detail",
          all({"name", "status", "detail"} <= set(c) for c in j["checks"]))


# ══════════════════════════════════════════════════════════════════
# 5. Backup lifecycle
# ══════════════════════════════════════════════════════════════════

_backup_name = None


def test_backup_lifecycle():
    global _backup_name
    section("POST /system/backup → list → download")

    r = client.get("/system/backups")
    check("T24 backups list returns 200", r.status_code == 200)
    before = len(r.json().get("backups", []))

    r = client.post("/system/backup")
    check("T25 backup create returns 200", r.status_code == 200)
    j = r.json()
    check("T26 returns backup_name",
          str(j.get("backup_name", "")).startswith("poe_backup_"))
    check("T27 returns file_count", j.get("file_count", 0) > 0)
    check("T28 returns manifest with app_version",
          j.get("manifest", {}).get("app_version") == APP_VERSION)
    _backup_name = j["backup_name"]

    r = client.get("/system/backups")
    backups = r.json().get("backups", [])
    check("T29 new backup appears in list", len(backups) == before + 1)
    check("T30 list entry has size_bytes",
          backups and backups[0]["size_bytes"] > 0)

    r = client.get(f"/system/backups/{_backup_name}/download")
    check("T31 download returns 200", r.status_code == 200)
    check("T32 download is a zip",
          r.headers["content-type"] == "application/zip"
          and r.content[:2] == b"PK")

    r = client.get("/system/backups/poe_backup_00000000_000000.zip/download")
    check("T33 unknown backup download → 404", r.status_code == 404)

    r = client.get("/system/backups/notaprefix.zip/download")
    check("T34 non-backup name rejected → 400", r.status_code == 400)


# ══════════════════════════════════════════════════════════════════
# 6. Restore guard
# ══════════════════════════════════════════════════════════════════


def test_restore():
    section("POST /system/restore")

    r = client.post("/system/restore",
                    json={"backup_name": _backup_name})
    check("T35 restore without confirm → 400", r.status_code == 400)
    j = r.json()
    check("T36 error envelope shape", j.get("status") == "error")
    check("T37 error mentions overwrite risk",
          "overwrite" in j.get("message", "").lower())

    r = client.post("/system/restore",
                    json={"backup_name": _backup_name, "confirm": False})
    check("T38 explicit confirm=false → 400", r.status_code == 400)

    r = client.post("/system/restore",
                    json={"backup_name": "poe_backup_missing.zip",
                          "confirm": True})
    check("T39 unknown backup → 404", r.status_code == 404)

    r = client.post("/system/restore",
                    json={"backup_name": _backup_name, "confirm": True})
    check("T40 restore with confirm succeeds", r.status_code == 200)
    j = r.json()
    check("T41 reports restored file count",
          j.get("restored_files", 0) > 0)

    r = client.post("/system/restore", json={"confirm": True})
    check("T42 missing backup_name → 422 validation error",
          r.status_code == 422)


# ══════════════════════════════════════════════════════════════════
# 7. Name validation / traversal
# ══════════════════════════════════════════════════════════════════


def test_name_validation():
    section("Backup Name Validation")
    for bad in ("../../etc/passwd", "poe_backup_..zip/../x",
                "..%2Fpoe_backup_x.zip", "poe_backup_a/../../b.zip"):
        r = client.post("/system/restore",
                        json={"backup_name": bad, "confirm": True})
        check(f"T43 rejects {bad!r}", r.status_code in (400, 404))

    r = client.get("/system/backups/..%2F..%2Fetc%2Fpasswd/download")
    check("T44 download traversal rejected", r.status_code in (400, 404))


# ══════════════════════════════════════════════════════════════════
# 8. No secrets
# ══════════════════════════════════════════════════════════════════


def test_no_secrets():
    section("No Secrets in System Responses")
    priv = os.getenv("PRIVATE_KEY", "")
    blob = ""
    for path in ("/system/status", "/system/version", "/system/paths",
                 "/system/doctor"):
        blob += client.get(path).text
    check("T45 private key value never returned",
          not priv or priv not in blob)
    check("T46 PINATA_JWT value never returned",
          not os.getenv("PINATA_JWT") or os.environ["PINATA_JWT"] not in blob)
    rpc = os.getenv("SEPOLIA_RPC_URL", "") or os.getenv("RPC_URL", "")
    check("T47 RPC URL value never returned", not rpc or rpc not in blob)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 15 Test Suite — System API                        ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_status()
    test_version()
    test_paths()
    test_doctor()
    test_backup_lifecycle()
    test_restore()
    test_name_validation()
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
