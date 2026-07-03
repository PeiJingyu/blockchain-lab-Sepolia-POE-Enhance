"""
version.py — Unified application version information (Stage 15)

Single source of truth for the application version and name.  The
evidence-model / schema / verification-standard versions are defined in
proof_client.evidence_model (Stage 14) and re-exported here so every
surface (CLI, API, dashboard, reports, backups) reads one module.
"""

from proof_client.evidence_model import (  # noqa: F401  (re-exports)
    EVIDENCE_MODEL_VERSION,
    SCHEMA_VERSION,
    VERIFICATION_STANDARD_VERSION,
)

APP_VERSION = "0.15.0"
APP_NAME = "Proof-of-Existence Local Evidence App"


def version_info() -> dict:
    """Return all version fields as a dict for CLI / API / dashboard use."""
    return {
        "app_name": APP_NAME,
        "app_version": APP_VERSION,
        "evidence_model_version": EVIDENCE_MODEL_VERSION,
        "schema_version": SCHEMA_VERSION,
        "verification_standard_version": VERIFICATION_STANDARD_VERSION,
    }
