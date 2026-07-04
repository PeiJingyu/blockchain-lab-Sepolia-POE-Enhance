"""
test_stage15_app_config.py — Stage 15 test suite (local config + init)

Tests:
  1. default_local_config() contents
  2. save / load roundtrip and resilience
  3. init_app() workflow

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m proof_client.test_stage15_app_config
"""

import json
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
    print(f"  ⚙️  {title}")
    print(f"{'━'*60}")


# ══════════════════════════════════════════════════════════════════
# 1. Defaults
# ══════════════════════════════════════════════════════════════════


def test_defaults():
    section("default_local_config()")
    from proof_client.app_config import default_local_config
    from proof_client.version import APP_VERSION

    with tempfile.TemporaryDirectory() as tmp:
        with patch.dict(os.environ, {"POE_APP_HOME": tmp}):
            cfg = default_local_config()
            check("T01 app_version matches version.py",
                  cfg["app_version"] == APP_VERSION)
            check("T02 app_version is current release", cfg["app_version"] == APP_VERSION)
            check("T03 dashboard host is loopback",
                  cfg["dashboard_host"] == "127.0.0.1")
            check("T04 dashboard port is 8000", cfg["dashboard_port"] == 8000)
            check("T05 evidence_model_version is 1.0",
                  cfg["evidence_model_version"] == "1.0")
            check("T06 schema_version is 1.0", cfg["schema_version"] == "1.0")
            check("T07 verification_standard_version is 1.0",
                  cfg["verification_standard_version"] == "1.0")
            check("T08 app_home matches override", cfg["app_home"] == tmp)
            check("T09 has default_network", "default_network" in cfg)

        with patch.dict(os.environ, {"POE_APP_HOME": tmp,
                                     "DEFAULT_NETWORK": "anvil"}):
            check("T10 default_network follows DEFAULT_NETWORK env",
                  default_local_config()["default_network"] == "anvil")


# ══════════════════════════════════════════════════════════════════
# 2. Save / load
# ══════════════════════════════════════════════════════════════════


def test_save_load():
    section("save_local_config() / load_local_config()")
    from proof_client.app_config import (
        default_local_config,
        load_local_config,
        save_local_config,
    )
    from proof_client.app_paths import get_local_config_path

    with tempfile.TemporaryDirectory() as tmp:
        with patch.dict(os.environ, {"POE_APP_HOME": tmp}):
            check("T11 load without file returns defaults",
                  load_local_config()["dashboard_port"] == 8000)

            cfg = default_local_config()
            cfg["dashboard_port"] = 9999
            path = save_local_config(cfg)
            check("T12 save creates config/local_config.json",
                  path == get_local_config_path() and path.is_file())
            check("T13 saved file is valid JSON",
                  json.loads(path.read_text())["dashboard_port"] == 9999)
            check("T14 load roundtrips saved values",
                  load_local_config()["dashboard_port"] == 9999)

            # partial file → defaults fill the gaps
            path.write_text(json.dumps({"dashboard_port": 8123}))
            loaded = load_local_config()
            check("T15 partial config keeps saved key",
                  loaded["dashboard_port"] == 8123)
            check("T16 partial config fills missing keys from defaults",
                  loaded["dashboard_host"] == "127.0.0.1")

            # corrupt file → defaults, no crash
            path.write_text("{not json!!")
            check("T17 corrupt config falls back to defaults",
                  load_local_config()["dashboard_port"] == 8000)

            # non-dict JSON → defaults
            path.write_text("[1, 2, 3]")
            check("T18 non-dict config falls back to defaults",
                  load_local_config()["dashboard_port"] == 8000)


# ══════════════════════════════════════════════════════════════════
# 3. init_app
# ══════════════════════════════════════════════════════════════════


def test_init_app():
    section("init_app()")
    from proof_client.app_config import init_app
    from proof_client.app_paths import APP_SUBDIRS, get_local_config_path

    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / "poe-home"
        with patch.dict(os.environ, {"POE_APP_HOME": str(home)}):
            result = init_app()

            check("T19 returns app_home", result["app_home"] == str(home))
            check("T20 returns steps list",
                  isinstance(result["steps"], list) and len(result["steps"]) > 0)
            check("T21 every step has status/message",
                  all("status" in s and "message" in s for s in result["steps"]))
            check("T22 statuses are ok/warn",
                  all(s["status"] in ("ok", "warn") for s in result["steps"]))

            missing = [d for d in APP_SUBDIRS if not (home / d).is_dir()]
            check("T23 creates the full directory tree",
                  not missing, f"missing: {missing}" if missing else "")
            check("T24 creates local_config.json",
                  get_local_config_path().is_file())
            from proof_client.version import APP_VERSION

            cfg = json.loads(get_local_config_path().read_text())
            check("T25 generated config has app_version",
                  cfg.get("app_version") == APP_VERSION)

            # second run keeps the existing config
            cfg["dashboard_port"] = 8555
            get_local_config_path().write_text(json.dumps(cfg))
            init_app()
            check("T26 re-init preserves existing config",
                  json.loads(get_local_config_path().read_text())
                  ["dashboard_port"] == 8555)

        # missing PRIVATE_KEY → warning step
        env = {k: v for k, v in os.environ.items() if k != "PRIVATE_KEY"}
        env["POE_APP_HOME"] = str(home)
        with patch.dict(os.environ, env, clear=True):
            result = init_app()
            warns = " ".join(
                s["message"] for s in result["steps"] if s["status"] == "warn"
            )
            check("T27 warns when PRIVATE_KEY missing", "PRIVATE_KEY" in warns)

        # secrets never end up in the generated config
        with patch.dict(os.environ, {"POE_APP_HOME": str(home)}):
            text = get_local_config_path().read_text()
            check("T28 config contains no PRIVATE_KEY key",
                  "PRIVATE_KEY" not in text)
            priv = os.getenv("PRIVATE_KEY", "")
            check("T29 config contains no private key value",
                  not priv or priv not in text)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 15 Test Suite — App Config & Init                 ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_defaults()
    test_save_load()
    test_init_app()

    total = _passed + _failed
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print(f"║  📊 Results: {_passed}/{total} passed, {_failed} failed")
    print("╚══════════════════════════════════════════════════════════╝")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
