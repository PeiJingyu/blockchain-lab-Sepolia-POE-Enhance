"""
app_paths.py — Standard local application data directory (Stage 15)

Resolves the "app home" directory that holds the local application's
config, logs and backups.  Resolution order:

  1. POE_APP_HOME environment variable (also how tests isolate themselves)
  2. ~/.poe-app  (macOS / Linux; %USERPROFILE%\\.poe-app on Windows)

All functions read the environment at call time, not import time, so a
test (or the CLI) can point POE_APP_HOME at a temporary directory.

Note: the evidence data itself (evidence/, packages/, reports/, the
SQLite db) still lives in the project data directories defined by
proof_client.config — the app home is the packaging layer on top
(config, logs, backups, app state).
"""

import os
from pathlib import Path

APP_HOME_ENV_KEY = "POE_APP_HOME"
DEFAULT_APP_DIRNAME = ".poe-app"

# Subdirectories created under the app home by ensure_app_dirs().
APP_SUBDIRS = (
    "evidence",
    "packages",
    "reports",
    "uploads",
    "tmp",
    "backups",
    "logs",
    "db",
    "config",
)


def get_app_home() -> Path:
    """Return the app home directory (POE_APP_HOME override, else ~/.poe-app)."""
    override = os.getenv(APP_HOME_ENV_KEY, "").strip()
    if override:
        return Path(override).expanduser()
    return Path.home() / DEFAULT_APP_DIRNAME


def get_evidence_dir() -> Path:
    return get_app_home() / "evidence"


def get_packages_dir() -> Path:
    return get_app_home() / "packages"


def get_reports_dir() -> Path:
    return get_app_home() / "reports"


def get_uploads_dir() -> Path:
    return get_app_home() / "uploads"


def get_tmp_dir() -> Path:
    return get_app_home() / "tmp"


def get_backup_dir() -> Path:
    return get_app_home() / "backups"


def get_logs_dir() -> Path:
    return get_app_home() / "logs"


def get_db_dir() -> Path:
    return get_app_home() / "db"


def get_config_dir() -> Path:
    return get_app_home() / "config"


def get_local_config_path() -> Path:
    return get_config_dir() / "local_config.json"


def get_app_state_path() -> Path:
    return get_app_home() / "app_state.json"


def ensure_app_dirs() -> Path:
    """Create the app home and all standard subdirectories; return app home."""
    home = get_app_home()
    home.mkdir(parents=True, exist_ok=True)
    for name in APP_SUBDIRS:
        (home / name).mkdir(parents=True, exist_ok=True)
    return home


def app_paths_summary() -> dict:
    """Return all resolved app paths (for `poe-app status` and /system/paths)."""
    from proof_client import config as _cfg

    home = get_app_home()
    return {
        "app_home": str(home),
        "app_home_exists": home.is_dir(),
        "config_file": str(get_local_config_path()),
        "backups_dir": str(get_backup_dir()),
        "logs_dir": str(get_logs_dir()),
        # Project data directories (where evidence actually lives today)
        "project_root": str(_cfg.PROJECT_ROOT),
        "evidence_dir": str(_cfg.EVIDENCE_DIR),
        "packages_dir": str(_cfg.PACKAGES_DIR),
        "reports_dir": str(_cfg.REPORTS_DIR),
        "uploads_dir": str(_cfg.UPLOADS_DIR),
        "database_path": str(_cfg.DB_PATH),
        "networks_dir": str(_cfg.PROJECT_ROOT / "networks"),
    }
