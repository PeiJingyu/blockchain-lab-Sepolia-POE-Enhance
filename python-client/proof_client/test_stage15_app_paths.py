"""
test_stage15_app_paths.py — Stage 15 test suite (app home resolution)

Tests:
  1. POE_APP_HOME override and ~/.poe-app fallback
  2. Standard subdirectory getters
  3. ensure_app_dirs() creation and idempotency
  4. app_paths_summary() contents

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m proof_client.test_stage15_app_paths
"""

import os
import sys
import tempfile
from pathlib import Path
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
    print(f"  📁 {title}")
    print(f"{'━'*60}")


# ══════════════════════════════════════════════════════════════════
# 1. App home resolution
# ══════════════════════════════════════════════════════════════════


def test_app_home_resolution():
    section("App Home Resolution")
    from proof_client.app_paths import (
        APP_HOME_ENV_KEY,
        DEFAULT_APP_DIRNAME,
        get_app_home,
    )

    check("T01 env key is POE_APP_HOME", APP_HOME_ENV_KEY == "POE_APP_HOME")

    with tempfile.TemporaryDirectory() as tmp:
        with patch.dict(os.environ, {"POE_APP_HOME": tmp}):
            check("T02 POE_APP_HOME override works",
                  get_app_home() == Path(tmp))

        with patch.dict(os.environ, {"POE_APP_HOME": ""}):
            home = get_app_home()
            check("T03 falls back to ~/.poe-app when unset",
                  home == Path.home() / DEFAULT_APP_DIRNAME)
            check("T04 default dirname is .poe-app",
                  DEFAULT_APP_DIRNAME == ".poe-app")

        with patch.dict(os.environ, {"POE_APP_HOME": "~/custom-poe"}):
            check("T05 tilde in POE_APP_HOME is expanded",
                  get_app_home() == Path.home() / "custom-poe")

        with patch.dict(os.environ, {"POE_APP_HOME": "   "}):
            check("T06 whitespace-only POE_APP_HOME ignored",
                  get_app_home() == Path.home() / DEFAULT_APP_DIRNAME)


# ══════════════════════════════════════════════════════════════════
# 2. Subdirectory getters
# ══════════════════════════════════════════════════════════════════


def test_subdir_getters():
    section("Subdirectory Getters")
    from proof_client import app_paths as ap

    with tempfile.TemporaryDirectory() as tmp:
        with patch.dict(os.environ, {"POE_APP_HOME": tmp}):
            home = Path(tmp)
            check("T07 evidence dir", ap.get_evidence_dir() == home / "evidence")
            check("T08 packages dir", ap.get_packages_dir() == home / "packages")
            check("T09 reports dir", ap.get_reports_dir() == home / "reports")
            check("T10 uploads dir", ap.get_uploads_dir() == home / "uploads")
            check("T11 tmp dir", ap.get_tmp_dir() == home / "tmp")
            check("T12 backups dir", ap.get_backup_dir() == home / "backups")
            check("T13 logs dir", ap.get_logs_dir() == home / "logs")
            check("T14 db dir", ap.get_db_dir() == home / "db")
            check("T15 config dir", ap.get_config_dir() == home / "config")
            check("T16 local config path",
                  ap.get_local_config_path() == home / "config" / "local_config.json")
            check("T17 app state path",
                  ap.get_app_state_path() == home / "app_state.json")


# ══════════════════════════════════════════════════════════════════
# 3. ensure_app_dirs
# ══════════════════════════════════════════════════════════════════


def test_ensure_app_dirs():
    section("ensure_app_dirs()")
    from proof_client.app_paths import APP_SUBDIRS, ensure_app_dirs

    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "nested" / "poe-home"
        with patch.dict(os.environ, {"POE_APP_HOME": str(target)}):
            returned = ensure_app_dirs()
            check("T18 returns the app home path", returned == target)
            check("T19 creates the app home (nested parents)", target.is_dir())
            missing = [d for d in APP_SUBDIRS if not (target / d).is_dir()]
            check("T20 creates every standard subdirectory",
                  not missing, f"missing: {missing}" if missing else "")
            check("T21 standard layout includes backups and logs",
                  "backups" in APP_SUBDIRS and "logs" in APP_SUBDIRS)
            check("T22 standard layout includes db and config",
                  "db" in APP_SUBDIRS and "config" in APP_SUBDIRS)

            # idempotency
            try:
                ensure_app_dirs()
                ok("T23 second call is idempotent")
            except Exception as exc:
                fail("T23 second call is idempotent", str(exc))


# ══════════════════════════════════════════════════════════════════
# 4. app_paths_summary
# ══════════════════════════════════════════════════════════════════


def test_paths_summary():
    section("app_paths_summary()")
    from proof_client.app_paths import app_paths_summary, ensure_app_dirs

    with tempfile.TemporaryDirectory() as tmp:
        with patch.dict(os.environ, {"POE_APP_HOME": tmp}):
            summary = app_paths_summary()
            for key in (
                "app_home", "app_home_exists", "config_file", "backups_dir",
                "logs_dir", "project_root", "evidence_dir", "packages_dir",
                "reports_dir", "uploads_dir", "database_path", "networks_dir",
            ):
                check(f"T24 summary has {key}", key in summary)
            check("T25 app_home matches override", summary["app_home"] == tmp)
            check("T26 app_home_exists true for existing dir",
                  summary["app_home_exists"] is True)
            check("T27 database path points at evidence.db",
                  summary["database_path"].endswith("evidence.db"))

        missing = Path(tmp) / "not-created"
        with patch.dict(os.environ, {"POE_APP_HOME": str(missing)}):
            check("T28 app_home_exists false before init",
                  app_paths_summary()["app_home_exists"] is False)
            ensure_app_dirs()
            check("T29 app_home_exists true after ensure_app_dirs",
                  app_paths_summary()["app_home_exists"] is True)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 15 Test Suite — App Paths                         ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_app_home_resolution()
    test_subdir_getters()
    test_ensure_app_dirs()
    test_paths_summary()

    total = _passed + _failed
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print(f"║  📊 Results: {_passed}/{total} passed, {_failed} failed")
    print("╚══════════════════════════════════════════════════════════╝")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
