"""
app_config.py — Local application configuration and initialization (Stage 15)

Manages ~/.poe-app/config/local_config.json and implements the
`poe-app init` workflow: create the app directory tree, write a default
config, make sure the SQLite database exists, and report anything that
still needs manual configuration (.env values such as RPC URL and
private key).
"""

import json
import os
from pathlib import Path

from proof_client.app_paths import (
    ensure_app_dirs,
    get_app_home,
    get_local_config_path,
)
from proof_client.version import (
    APP_VERSION,
    EVIDENCE_MODEL_VERSION,
    SCHEMA_VERSION,
    VERIFICATION_STANDARD_VERSION,
)

DEFAULT_DASHBOARD_HOST = "127.0.0.1"
DEFAULT_DASHBOARD_PORT = 8000


def default_local_config() -> dict:
    """Return the default local_config.json contents."""
    return {
        "app_version": APP_VERSION,
        "default_network": os.getenv("DEFAULT_NETWORK", "sepolia"),
        "dashboard_host": DEFAULT_DASHBOARD_HOST,
        "dashboard_port": DEFAULT_DASHBOARD_PORT,
        "auto_open_browser": False,
        "app_home": str(get_app_home()),
        "evidence_model_version": EVIDENCE_MODEL_VERSION,
        "schema_version": SCHEMA_VERSION,
        "verification_standard_version": VERIFICATION_STANDARD_VERSION,
    }


def load_local_config() -> dict:
    """Load local_config.json, filling in defaults for missing keys.

    Returns pure defaults when the file does not exist yet.
    """
    cfg = default_local_config()
    path = get_local_config_path()
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                cfg.update(data)
        except (json.JSONDecodeError, OSError):
            pass  # fall back to defaults; doctor reports the broken file
    return cfg


def save_local_config(cfg: dict) -> Path:
    """Write local_config.json (creating parent dirs) and return its path."""
    path = get_local_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    return path


def _ensure_database(db_path: Path) -> bool:
    """Initialise the evidence SQLite database; True if newly created."""
    created = not db_path.exists()
    from proof_client.evidence_repository import _get_conn

    conn = _get_conn(db_path)
    conn.close()
    return created


def init_app() -> dict:
    """Run the `poe-app init` workflow.

    Returns {"app_home": str, "steps": [{"status": "ok"|"warn", "message": str}]}
    """
    from proof_client import config as _cfg

    steps: list[dict] = []

    def ok(message: str):
        steps.append({"status": "ok", "message": message})

    def warn(message: str):
        steps.append({"status": "warn", "message": message})

    home = ensure_app_dirs()
    ok(f"App home: {home}")
    ok("Evidence directory created")
    ok("Packages directory created")
    ok("Reports directory created")
    ok("Backups directory created")
    ok("Logs directory created")

    config_path = get_local_config_path()
    if config_path.is_file():
        ok(f"Config file exists: {config_path}")
    else:
        save_local_config(default_local_config())
        ok(f"Config file created: {config_path}")

    try:
        _ensure_database(_cfg.DB_PATH)
        ok(f"SQLite database initialized: {_cfg.DB_PATH}")
    except Exception as exc:
        warn(f"SQLite database could not be initialized: {exc}")

    env_path = _cfg.PROJECT_ROOT / ".env"
    if env_path.is_file():
        ok(f".env file found: {env_path}")
    else:
        warn(f".env file not found (copy .env.example): {env_path}")

    default_network = os.getenv("DEFAULT_NETWORK", "sepolia")
    try:
        from proof_client.network_config import load_network_config

        cfg = load_network_config(default_network)
        ok(f"Default network config: {cfg.network_key} (chain {cfg.chain_id})")
        if not cfg.rpc_url:
            warn(f"{cfg.rpc_url_env_key} is not configured")
        if not cfg.contract_address:
            warn(f"{cfg.contract_address_env_key} is not configured")
    except ValueError as exc:
        warn(str(exc))

    if not os.getenv("PRIVATE_KEY", ""):
        warn("PRIVATE_KEY is not configured (on-chain registration disabled)")

    return {"app_home": str(home), "steps": steps}
