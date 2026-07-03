"""
test_stage15_app_cli.py — Stage 15 test suite (poe-app CLI)

Tests:
  1. Parser structure
  2. version / status commands
  3. init command
  4. doctor command
  5. backup / restore commands (restore requires --confirm)
  6. run command config building (no server started)
  7. python -m proof_client.app forwarding

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m proof_client.test_stage15_app_cli
"""

import contextlib
import io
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
    print(f"  ⌨️  {title}")
    print(f"{'━'*60}")


def run_cli(argv) -> tuple[int, str]:
    """Run the CLI capturing stdout; return (exit_code, output)."""
    from proof_client.app_cli import main

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = main(argv)
    return code, buf.getvalue()


@contextlib.contextmanager
def temp_home():
    with tempfile.TemporaryDirectory() as tmp:
        home = str(Path(tmp) / "poe-home")
        with patch.dict(os.environ, {"POE_APP_HOME": home}):
            yield Path(home)


# ══════════════════════════════════════════════════════════════════
# 1. Parser
# ══════════════════════════════════════════════════════════════════


def test_parser():
    section("Parser Structure")
    from proof_client.app_cli import build_parser

    parser = build_parser()
    check("T01 prog is poe-app", parser.prog == "poe-app")

    for cmd in ("init", "run", "status", "doctor", "backup", "restore",
                "version"):
        try:
            args = parser.parse_args(
                [cmd] + (["b.zip"] if cmd == "restore" else []))
            check(f"T02 subcommand parses: {cmd}", args.command == cmd)
        except SystemExit:
            fail(f"T02 subcommand parses: {cmd}", "SystemExit")

    args = parser.parse_args(["run", "--host", "0.0.0.0", "--port", "9001"])
    check("T03 run accepts --host/--port",
          args.host == "0.0.0.0" and args.port == 9001)
    args = parser.parse_args(["restore", "b.zip", "--confirm"])
    check("T04 restore accepts --confirm", args.confirm is True)
    args = parser.parse_args(["restore", "b.zip"])
    check("T05 restore --confirm defaults to False", args.confirm is False)
    args = parser.parse_args(["doctor", "--check-rpc"])
    check("T06 doctor accepts --check-rpc", args.check_rpc is True)


# ══════════════════════════════════════════════════════════════════
# 2. version / status / no-args
# ══════════════════════════════════════════════════════════════════


def test_version_and_status():
    section("version / status")
    from proof_client.version import APP_NAME, APP_VERSION

    with temp_home():
        code, out = run_cli(["version"])
        check("T07 version exits 0", code == 0)
        check("T08 version prints app version", APP_VERSION in out)
        check("T09 version prints app name", APP_NAME in out)
        check("T10 version prints evidence model version", "1.0" in out)

        code, out = run_cli(["version", "--json"])
        try:
            data = json.loads(out)
            check("T11 version --json is valid JSON", True)
            check("T12 json has all version fields",
                  {"app_name", "app_version", "evidence_model_version",
                   "schema_version",
                   "verification_standard_version"} <= set(data))
        except json.JSONDecodeError as exc:
            fail("T11 version --json is valid JSON", str(exc))

        code, out = run_cli(["status"])
        check("T13 status exits 0", code == 0)
        check("T14 status shows app home", "poe-home" in out)
        check("T15 status flags missing home",
              "run `poe-app init`" in out)

        code, out = run_cli([])
        check("T16 no args prints help, exits 0",
              code == 0 and "usage" in out.lower())


# ══════════════════════════════════════════════════════════════════
# 3. init
# ══════════════════════════════════════════════════════════════════


def test_init():
    section("init")
    with temp_home() as home:
        code, out = run_cli(["init"])
        check("T17 init exits 0", code == 0)
        check("T18 init creates app home", home.is_dir())
        check("T19 init creates config file",
              (home / "config" / "local_config.json").is_file())
        check("T20 init prints [OK] steps", "[OK]" in out)
        check("T21 init suggests doctor", "poe-app doctor" in out)

        code, out = run_cli(["status"])
        check("T22 status after init shows home exists",
              "run `poe-app init`" not in out)


# ══════════════════════════════════════════════════════════════════
# 4. doctor
# ══════════════════════════════════════════════════════════════════


def test_doctor():
    section("doctor")
    with temp_home():
        code, out = run_cli(["init"])
        code, out = run_cli(["doctor"])
        check("T23 doctor exits 0 when not NOT_READY", code == 0)
        check("T24 doctor prints readiness", "Readiness:" in out)
        check("T25 doctor prints checks", "[OK]" in out)

        env = {k: v for k, v in os.environ.items()}
        env["DEFAULT_NETWORK"] = "no_such_network"
        with patch.dict(os.environ, env, clear=True):
            code, out = run_cli(["doctor"])
            check("T26 doctor exits 1 when NOT_READY",
                  code == 1 and "NOT_READY" in out)


# ══════════════════════════════════════════════════════════════════
# 5. backup / restore
# ══════════════════════════════════════════════════════════════════


def test_backup_restore():
    section("backup / restore")
    with temp_home() as home:
        run_cli(["init"])
        code, out = run_cli(["backup"])
        check("T27 backup exits 0", code == 0)
        check("T28 backup prints archive path", "poe_backup_" in out)
        backups = list((home / "backups").glob("poe_backup_*.zip"))
        check("T29 backup zip written to app home", len(backups) == 1)
        check("T30 backup output mentions exclusions", ".env" in out)

        zip_path = str(backups[0])
        code, out = run_cli(["restore", zip_path])
        check("T31 restore without --confirm exits 1", code == 1)
        check("T32 restore without --confirm warns of overwrite",
              "overwrite" in out.lower())
        check("T33 restore without --confirm names the flag",
              "--confirm" in out)

        code, out = run_cli(["restore", zip_path, "--confirm"])
        check("T34 restore with --confirm exits 0", code == 0)
        check("T35 restore reports file count", "Files restored:" in out)

        code, out = run_cli(["restore", str(home / "nope.zip"), "--confirm"])
        check("T36 restore of missing archive exits 1",
              code == 1 and "not found" in out.lower())


# ══════════════════════════════════════════════════════════════════
# 6. run config
# ══════════════════════════════════════════════════════════════════


def test_run_config():
    section("run (uvicorn config only)")
    from proof_client.app_cli import build_uvicorn_config

    with temp_home():
        cfg = build_uvicorn_config()
        check("T37 app target is api.main:app", cfg["app"] == "api.main:app")
        check("T38 default host is loopback", cfg["host"] == "127.0.0.1")
        check("T39 default port is 8000", cfg["port"] == 8000)
        check("T40 reload defaults off", cfg["reload"] is False)

        cfg = build_uvicorn_config(host="0.0.0.0", port=9002, reload=True)
        check("T41 explicit host/port/reload honoured",
              cfg["host"] == "0.0.0.0" and cfg["port"] == 9002
              and cfg["reload"] is True)

        # local_config.json overrides defaults
        from proof_client.app_config import default_local_config, save_local_config

        lc = default_local_config()
        lc["dashboard_port"] = 8777
        save_local_config(lc)
        check("T42 config file port honoured",
              build_uvicorn_config()["port"] == 8777)


# ══════════════════════════════════════════════════════════════════
# 7. python -m proof_client.app forwarding
# ══════════════════════════════════════════════════════════════════


def test_app_module_forwarding():
    section("python -m proof_client.app")
    import proof_client.app as app_mod

    calls = []
    with patch.object(app_mod, "cli_main", lambda argv: calls.append(argv) or 0):
        code = app_mod.main([])
        check("T43 no args defaults to run", calls[-1] == ["run"])
        check("T44 forwards exit code", code == 0)
        app_mod.main(["doctor"])
        check("T45 explicit args forwarded", calls[-1] == ["doctor"])


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 15 Test Suite — poe-app CLI                       ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_parser()
    test_version_and_status()
    test_init()
    test_doctor()
    test_backup_restore()
    test_run_config()
    test_app_module_forwarding()

    total = _passed + _failed
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print(f"║  📊 Results: {_passed}/{total} passed, {_failed} failed")
    print("╚══════════════════════════════════════════════════════════╝")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
