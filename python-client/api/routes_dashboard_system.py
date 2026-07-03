"""
routes_dashboard_system.py — Stage 15 dashboard system pages.

    GET  /dashboard/system    app state, versions, readiness, warnings
    GET  /dashboard/settings  read-only configuration view (secrets hidden)
    GET  /dashboard/backup    create / list / download / restore backups
    POST /dashboard/backup/create
    POST /dashboard/backup/restore   (requires confirm checkbox)
    GET  /dashboard/about     project, versions, license, security notice

SECURITY: the settings page shows only "configured: yes/no" for RPC URLs
and keys — never the actual values.  Restore requires an explicit
confirmation checkbox because it can overwrite local evidence data.
"""

import os
import sqlite3
from pathlib import Path

from fastapi import APIRouter, Form, Request
from fastapi.templating import Jinja2Templates

from api.routes_dashboard import _error, _render
from proof_client.app_config import load_local_config
from proof_client.app_health import run_doctor
from proof_client.app_paths import app_paths_summary
from proof_client.backup_restore import (
    create_backup,
    list_backups,
    restore_backup,
)
from proof_client.network_config import list_network_configs
from proof_client.version import version_info

_WEB_DIR = Path(__file__).resolve().parents[1] / "web"
templates = Jinja2Templates(directory=str(_WEB_DIR / "templates"))

router = APIRouter()

LOCAL_ONLY_NOTICE = (
    "This application is designed to run on 127.0.0.1 for local evidence "
    "management. Do not bind it to 0.0.0.0 or expose it to the public "
    "internet without adding authentication and access control."
)


# ── System ─────────────────────────────────────────────────────────


@router.get("/dashboard/system")
def system_page(request: Request):
    try:
        from proof_client import config as _cfg

        info = version_info()
        paths = app_paths_summary()
        cfg = load_local_config()
        report = run_doctor(check_rpc=False)
        try:
            conn = sqlite3.connect(str(_cfg.DB_PATH))
            conn.execute("SELECT 1")
            conn.close()
            db_ok = True
        except sqlite3.Error:
            db_ok = False

        return _render(
            request,
            "system.html",
            {
                "title": "System Status",
                "info": info,
                "paths": paths,
                "local_cfg": cfg,
                "db_ok": db_ok,
                "report": report,
                "networks": [
                    {"key": c.network_key, "name": c.display_name,
                     "chain_id": c.chain_id}
                    for c in list_network_configs()
                ],
                "local_only_notice": LOCAL_ONLY_NOTICE,
            },
        )
    except Exception as exc:
        return _error(request, str(exc), title="System Error", status_code=500)


# ── Settings (read-only) ───────────────────────────────────────────


@router.get("/dashboard/settings")
def settings_page(request: Request):
    try:
        cfg = load_local_config()
        networks = []
        for c in list_network_configs():
            networks.append({
                "key": c.network_key,
                "name": c.display_name,
                "chain_id": c.chain_id,
                "rpc_configured": bool(c.rpc_url),
                "contract_configured": bool(c.contract_address),
                "rpc_env_key": c.rpc_url_env_key,
                "contract_env_key": c.contract_address_env_key,
            })
        return _render(
            request,
            "settings.html",
            {
                "title": "Settings",
                "local_cfg": cfg,
                "default_network": os.getenv("DEFAULT_NETWORK", "sepolia"),
                "networks": networks,
                "private_key_configured": bool(os.getenv("PRIVATE_KEY", "")),
                "ipfs_provider": os.getenv("IPFS_PROVIDER", "mock"),
                "ipfs_token_configured": bool(os.getenv("PINATA_JWT", "")),
                "local_only_notice": LOCAL_ONLY_NOTICE,
            },
        )
    except Exception as exc:
        return _error(request, str(exc), title="Settings Error", status_code=500)


# ── Backup ─────────────────────────────────────────────────────────


def _backup_page(request: Request, message: str = "", error: str = ""):
    return _render(
        request,
        "backup.html",
        {
            "title": "Backup & Restore",
            "backups": list_backups(),
            "message": message,
            "error": error,
        },
    )


@router.get("/dashboard/backup")
def backup_page(request: Request):
    try:
        return _backup_page(request)
    except Exception as exc:
        return _error(request, str(exc), title="Backup Error", status_code=500)


@router.post("/dashboard/backup/create")
async def backup_create_submit(request: Request):
    try:
        result = create_backup()
        return _backup_page(
            request,
            message=f"Backup created: {result['backup_name']} "
                    f"({result['file_count']} files)",
        )
    except Exception as exc:
        return _error(request, str(exc), title="Backup Error")


@router.post("/dashboard/backup/restore")
async def backup_restore_submit(
    request: Request,
    backup_name: str = Form(...),
    confirm: str = Form(""),
):
    if confirm not in ("1", "on", "true"):
        return _backup_page(
            request,
            error="Restore requires the confirmation checkbox — it may "
                  "overwrite local evidence data.",
        )
    try:
        from api.routes_system import _safe_backup_path

        path = _safe_backup_path(backup_name)
        result = restore_backup(path, confirm=True)
        return _backup_page(
            request,
            message=f"Restore completed: {result['restored_files']} files "
                    f"restored from {backup_name}",
        )
    except Exception as exc:
        return _error(request, str(exc), title="Restore Error")


# ── About ──────────────────────────────────────────────────────────


@router.get("/dashboard/about")
def about_page(request: Request):
    info = version_info()
    return _render(
        request,
        "about.html",
        {
            "title": "About",
            "info": info,
            "github_url": "https://github.com/Jeremy-Pei/blockchain-lab-Sepolia-POE-Enhance",
            "local_only_notice": LOCAL_ONLY_NOTICE,
        },
    )
