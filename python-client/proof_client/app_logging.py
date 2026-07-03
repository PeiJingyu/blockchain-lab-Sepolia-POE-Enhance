"""
app_logging.py — Application logging (Stage 15)

Writes rotating log files under <app home>/logs/:

    app.log    application lifecycle events (init, run, backup, restore)
    api.log    API/service events
    error.log  WARNING and above from every logger

SECURITY: never log secrets.  Callers must not pass PRIVATE_KEY values,
encryption passwords, raw file contents, or full RPC URLs (which often
embed API keys) to these loggers.  redact() is provided as a helper for
values that must be mentioned but not revealed.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from proof_client.app_paths import get_logs_dir

_MAX_BYTES = 1_000_000
_BACKUP_COUNT = 3
_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"

APP_LOGGER_NAME = "poe_app"
API_LOGGER_NAME = "poe_api"

_configured_dirs: set[str] = set()


def redact(value: str) -> str:
    """Return a safe placeholder for a secret ('configured' / 'not configured')."""
    return "configured" if value else "not configured"


def _make_handler(path: Path, level: int) -> RotatingFileHandler:
    handler = RotatingFileHandler(
        path, maxBytes=_MAX_BYTES, backupCount=_BACKUP_COUNT, encoding="utf-8"
    )
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(_FORMAT))
    return handler


def setup_logging() -> Path:
    """Configure app/api/error log files under the logs dir; return the dir.

    Idempotent per logs directory: calling twice adds no duplicate handlers.
    """
    logs_dir = get_logs_dir()
    logs_dir.mkdir(parents=True, exist_ok=True)
    key = str(logs_dir)
    if key in _configured_dirs:
        return logs_dir

    error_handler = _make_handler(logs_dir / "error.log", logging.WARNING)

    app_logger = logging.getLogger(APP_LOGGER_NAME)
    app_logger.setLevel(logging.INFO)
    app_logger.addHandler(_make_handler(logs_dir / "app.log", logging.INFO))
    app_logger.addHandler(error_handler)

    api_logger = logging.getLogger(API_LOGGER_NAME)
    api_logger.setLevel(logging.INFO)
    api_logger.addHandler(_make_handler(logs_dir / "api.log", logging.INFO))
    api_logger.addHandler(error_handler)

    _configured_dirs.add(key)
    return logs_dir


def get_app_logger() -> logging.Logger:
    setup_logging()
    return logging.getLogger(APP_LOGGER_NAME)


def get_api_logger() -> logging.Logger:
    setup_logging()
    return logging.getLogger(API_LOGGER_NAME)


def reset_logging() -> None:
    """Detach all handlers (used by tests that switch POE_APP_HOME)."""
    for name in (APP_LOGGER_NAME, API_LOGGER_NAME):
        logger = logging.getLogger(name)
        for handler in list(logger.handlers):
            logger.removeHandler(handler)
            handler.close()
    _configured_dirs.clear()
