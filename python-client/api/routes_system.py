"""
routes_system.py — Stage 15 system status / packaging endpoints.

    GET  /system/status    quick app state summary
    GET  /system/version   unified version fields
    GET  /system/paths     resolved app + data paths
    GET  /system/doctor    full health check report
    GET  /system/backups   list backup archives
    GET  /system/backups/{name}/download   download a backup zip
    POST /system/backup    create a backup archive
    POST /system/restore   restore from a backup (requires confirm=true)

SECURITY: local use only.  Endpoints expose filesystem paths and can
overwrite evidence data on restore — never expose this service publicly.
Secret values (.env, PRIVATE_KEY, passwords) are never returned and are
never included in backups.
"""

import sqlite3

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from proof_client.app_config import load_local_config
from proof_client.app_health import run_doctor
from proof_client.app_paths import app_paths_summary, get_backup_dir
from proof_client.backup_restore import (
    BACKUP_PREFIX,
    create_backup,
    list_backups,
    restore_backup,
)
from proof_client.version import version_info

router = APIRouter()


class RestoreRequest(BaseModel):
    backup_name: str
    confirm: bool = False


# ── Status / version / paths ───────────────────────────────────────


@router.get("/status")
def system_status() -> dict:
    """Quick application state summary for the dashboard/system page."""
    from proof_client import config as _cfg

    info = version_info()
    cfg = load_local_config()
    try:
        conn = sqlite3.connect(str(_cfg.DB_PATH))
        conn.execute("SELECT 1")
        conn.close()
        db_ok = True
    except sqlite3.Error:
        db_ok = False

    return {
        "status": "ok",
        "app_name": info["app_name"],
        "app_version": info["app_version"],
        "evidence_model_version": info["evidence_model_version"],
        "schema_version": info["schema_version"],
        "verification_standard_version": info["verification_standard_version"],
        "default_network": cfg.get("default_network", "sepolia"),
        "app_home": app_paths_summary()["app_home"],
        "database_accessible": db_ok,
        "dashboard_enabled": True,
        "local_only_notice": (
            "This application is designed to run on 127.0.0.1 for local "
            "evidence management. Do not expose it to the public internet."
        ),
    }


@router.get("/version")
def system_version() -> dict:
    return {"status": "ok", **version_info()}


@router.get("/paths")
def system_paths() -> dict:
    return {"status": "ok", "paths": app_paths_summary()}


@router.get("/doctor")
def system_doctor(check_rpc: bool = False) -> dict:
    report = run_doctor(check_rpc=check_rpc)
    return {"status": "ok", **report}


# ── Backups ────────────────────────────────────────────────────────


def _safe_backup_path(name: str):
    """Resolve a backup name to a path inside the backups dir, or 404/400."""
    if "/" in name or "\\" in name or ".." in name or not name.startswith(BACKUP_PREFIX):
        raise HTTPException(status_code=400, detail=f"Invalid backup name: {name!r}")
    path = get_backup_dir() / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail=f"Backup not found: {name}")
    return path


@router.get("/backups")
def system_backups() -> dict:
    return {"status": "ok", "backups": list_backups()}


@router.get("/backups/{name}/download")
def system_backup_download(name: str):
    path = _safe_backup_path(name)
    return FileResponse(path, media_type="application/zip", filename=path.name)


@router.post("/backup")
def system_backup() -> dict:
    result = create_backup()
    return {"status": "ok", **result}


@router.post("/restore")
def system_restore(req: RestoreRequest) -> dict:
    if not req.confirm:
        raise HTTPException(
            status_code=400,
            detail="Restore may overwrite local evidence data. "
                   'Set {"confirm": true} to proceed.',
        )
    path = _safe_backup_path(req.backup_name)
    try:
        result = restore_backup(path, confirm=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"status": "ok", **result}
