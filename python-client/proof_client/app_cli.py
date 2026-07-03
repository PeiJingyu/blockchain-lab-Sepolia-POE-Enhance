"""
app_cli.py — Unified `poe-app` application CLI (Stage 15)

Subcommands:
    poe-app init      initialise app home, config file, database
    poe-app run       start the FastAPI + dashboard local service
    poe-app status    show app version, paths and quick state
    poe-app doctor    full health check with readiness grading
    poe-app backup    create a backup zip of evidence data
    poe-app restore   restore from a backup zip (requires --confirm)
    poe-app version   show all version fields

Also runnable without installation:
    PYTHONPATH=. python -m proof_client.app run
"""

import argparse
import json
import sys

from proof_client.version import APP_NAME, APP_VERSION, version_info

_STATUS_ICONS = {"ok": "[OK]  ", "warn": "[WARN]", "fail": "[FAIL]"}


# ── init ───────────────────────────────────────────────────────────


def cmd_init(args) -> int:
    from proof_client.app_config import init_app
    from proof_client.app_logging import get_app_logger

    print(f"Initializing {APP_NAME}...\n")
    result = init_app()
    for step in result["steps"]:
        print(f"{_STATUS_ICONS[step['status']]} {step['message']}")
    print("\nInitialization complete.")
    print("Run `poe-app doctor` for a full check.")
    get_app_logger().info("init completed: app_home=%s", result["app_home"])
    return 0


# ── run ────────────────────────────────────────────────────────────


def build_uvicorn_config(host: str | None = None, port: int | None = None,
                         reload: bool = False) -> dict:
    """Build the uvicorn keyword arguments (separated for testability)."""
    from proof_client.app_config import load_local_config

    cfg = load_local_config()
    return {
        "app": "api.main:app",
        "host": host or cfg.get("dashboard_host", "127.0.0.1"),
        "port": int(port or cfg.get("dashboard_port", 8000)),
        "reload": reload,
    }


def cmd_run(args) -> int:
    from proof_client.app_logging import get_app_logger

    uv_cfg = build_uvicorn_config(host=args.host, port=args.port,
                                  reload=args.reload)
    print(f"{APP_NAME}")
    print(f"Version: v{APP_VERSION}\n")
    print("Dashboard:")
    print(f"http://{uv_cfg['host']}:{uv_cfg['port']}/\n")
    print("API Docs:")
    print(f"http://{uv_cfg['host']}:{uv_cfg['port']}/docs\n")
    if uv_cfg["host"] not in ("127.0.0.1", "localhost"):
        print("WARNING: binding to a non-loopback address exposes this app "
              "beyond your machine. It has no authentication — do not do "
              "this on an untrusted network.\n")
    get_app_logger().info("app start: host=%s port=%s", uv_cfg["host"], uv_cfg["port"])

    import uvicorn

    uvicorn.run(**uv_cfg)
    get_app_logger().info("app stop")
    return 0


# ── status ─────────────────────────────────────────────────────────


def cmd_status(args) -> int:
    from proof_client.app_paths import app_paths_summary
    from proof_client.app_config import load_local_config

    info = version_info()
    paths = app_paths_summary()
    cfg = load_local_config()

    print(f"{APP_NAME}")
    print(f"Version: v{info['app_version']}")
    print(f"Evidence Model: v{info['evidence_model_version']}  "
          f"Schema: v{info['schema_version']}  "
          f"Verification Standard: v{info['verification_standard_version']}\n")
    print(f"App home:       {paths['app_home']}"
          + ("" if paths["app_home_exists"] else "  (missing — run `poe-app init`)"))
    print(f"Config file:    {paths['config_file']}")
    print(f"Evidence dir:   {paths['evidence_dir']}")
    print(f"Database:       {paths['database_path']}")
    print(f"Backups dir:    {paths['backups_dir']}")
    print(f"Default network: {cfg.get('default_network', 'sepolia')}")
    return 0


# ── doctor ─────────────────────────────────────────────────────────


def cmd_doctor(args) -> int:
    from proof_client.app_health import run_doctor
    from proof_client.app_logging import get_app_logger

    print(f"{APP_NAME} — Doctor\n")
    report = run_doctor(check_rpc=args.check_rpc)
    for c in report["checks"]:
        detail = f": {c['detail']}" if c["detail"] else ""
        print(f"{_STATUS_ICONS[c['status']]} {c['name']}{detail}")
    print(f"\nReadiness: {report['readiness']}")
    print(f"Warnings: {report['warnings']}  Failures: {report['failures']}")
    if report["warnings"]:
        get_app_logger().warning(
            "doctor: %d warnings, readiness=%s",
            report["warnings"], report["readiness"],
        )
    return 1 if report["readiness"] == "NOT_READY" else 0


# ── backup / restore ───────────────────────────────────────────────


def cmd_backup(args) -> int:
    from proof_client.backup_restore import create_backup
    from proof_client.app_logging import get_app_logger

    result = create_backup(output_dir=args.output_dir)
    print("Backup created:")
    print(result["backup_path"])
    print(f"Files archived: {result['file_count']}")
    print("Excluded (never archived): .env, PRIVATE_KEY, passwords, uploads, tmp")
    get_app_logger().info(
        "backup created: %s (%d files)",
        result["backup_name"], result["file_count"],
    )
    return 0


def cmd_restore(args) -> int:
    from proof_client.backup_restore import restore_backup
    from proof_client.app_logging import get_app_logger

    if not args.confirm:
        print("This may overwrite local evidence data.")
        print("Use --confirm to proceed.")
        return 1
    try:
        result = restore_backup(args.backup, confirm=True)
    except ValueError as exc:
        print(f"Restore failed: {exc}")
        return 1
    print("Restore completed.")
    print(f"Files restored: {result['restored_files']}")
    get_app_logger().info(
        "restore completed: %s (%d files)",
        result["backup_path"], result["restored_files"],
    )
    return 0


# ── version ────────────────────────────────────────────────────────


def cmd_version(args) -> int:
    info = version_info()
    if args.json:
        print(json.dumps(info, indent=2))
        return 0
    print(f"{info['app_name']}")
    print(f"App version:                    {info['app_version']}")
    print(f"Evidence model version:         {info['evidence_model_version']}")
    print(f"Schema version:                 {info['schema_version']}")
    print(f"Verification standard version:  {info['verification_standard_version']}")
    return 0


# ── parser ─────────────────────────────────────────────────────────


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="poe-app",
        description=f"{APP_NAME} — local-first proof-of-existence evidence "
                    "application (local use only; do not expose publicly).",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("init", help="initialise app home, config and database")

    p_run = sub.add_parser("run", help="start the local FastAPI + dashboard service")
    p_run.add_argument("--host", default=None, help="bind host (default from config)")
    p_run.add_argument("--port", type=int, default=None, help="bind port")
    p_run.add_argument("--reload", action="store_true", help="auto-reload (dev)")

    sub.add_parser("status", help="show app version, paths and state")

    p_doc = sub.add_parser("doctor", help="run full health checks")
    p_doc.add_argument("--check-rpc", action="store_true",
                       help="also probe RPC reachability (network traffic)")

    p_bak = sub.add_parser("backup", help="create a backup zip of evidence data")
    p_bak.add_argument("--output-dir", default=None, help="backup output directory")

    p_res = sub.add_parser("restore", help="restore evidence data from a backup zip")
    p_res.add_argument("backup", help="path to a poe_backup_*.zip archive")
    p_res.add_argument("--confirm", action="store_true",
                       help="acknowledge that local data may be overwritten")

    p_ver = sub.add_parser("version", help="show version information")
    p_ver.add_argument("--json", action="store_true", help="machine-readable output")

    return parser


_COMMANDS = {
    "init": cmd_init,
    "run": cmd_run,
    "status": cmd_status,
    "doctor": cmd_doctor,
    "backup": cmd_backup,
    "restore": cmd_restore,
    "version": cmd_version,
}


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0
    return _COMMANDS[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
