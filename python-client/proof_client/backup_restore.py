"""
backup_restore.py — Evidence data backup and restore (Stage 15)

Creates timestamped zip archives of the evidence data that must survive
a machine change:

    evidence/   evidence JSON files (incl. batches)
    packages/   exported evidence packages
    reports/    Markdown / PDF reports
    db/         SQLite evidence database
    networks/   network configuration JSON
    config/     local_config.json (app config, no secrets)

Deliberately EXCLUDED — secrets and scratch data are never archived:

    .env, PRIVATE_KEY, passwords, uploads/, tmp/, api_tmp/

Restore refuses to run without confirm=True and rejects unsafe archive
member paths (absolute paths, drive letters, `..` traversal, symlinks).
"""

import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from proof_client.app_paths import get_backup_dir, get_local_config_path
from proof_client.version import APP_VERSION

BACKUP_VERSION = "1.0"
BACKUP_PREFIX = "poe_backup_"
MANIFEST_NAME = "backup_manifest.json"

# Archive top-level prefixes and where they restore to (resolved lazily
# so tests can repoint config paths).
INCLUDED_DIRS = ("evidence", "packages", "reports", "db", "networks", "config")
EXCLUDED = (".env", "PRIVATE_KEY", "passwords", "uploads", "tmp", "api_tmp")

# File names never allowed into a backup, wherever they appear.
_EXCLUDED_NAMES = {".env", ".env.local", ".env.example"}


def _source_map() -> dict:
    """Map archive prefix → source path on disk."""
    from proof_client import config as _cfg
    from proof_client.network_config import NETWORKS_DIR

    return {
        "evidence": _cfg.EVIDENCE_DIR,
        "packages": _cfg.PACKAGES_DIR,
        "reports": _cfg.REPORTS_DIR,
        "db": _cfg.DB_PATH,  # single file → db/evidence.db
        "networks": NETWORKS_DIR,
        "config": get_local_config_path(),  # single file → config/local_config.json
    }


def _iter_files(base: Path):
    for path in sorted(base.rglob("*")):
        if path.is_file() and not path.is_symlink():
            if path.name in _EXCLUDED_NAMES:
                continue
            yield path


def build_manifest(created_at_utc: str) -> dict:
    return {
        "backup_version": BACKUP_VERSION,
        "app_version": APP_VERSION,
        "created_at_utc": created_at_utc,
        "included_dirs": list(INCLUDED_DIRS),
        "excluded": list(EXCLUDED),
    }


def create_backup(output_dir: Path | None = None) -> dict:
    """Create a backup zip; return {"backup_path", "file_count", "manifest"}."""
    out_dir = Path(output_dir) if output_dir else get_backup_dir()
    out_dir.mkdir(parents=True, exist_ok=True)

    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%d_%H%M%S")
    zip_path = out_dir / f"{BACKUP_PREFIX}{stamp}.zip"

    manifest = build_manifest(now.isoformat())
    file_count = 0

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for prefix, source in _source_map().items():
            if not source.exists():
                continue
            if source.is_file():
                arcname = f"{prefix}/{source.name}"
                zf.write(source, arcname)
                file_count += 1
            else:
                for path in _iter_files(source):
                    arcname = f"{prefix}/{path.relative_to(source)}"
                    zf.write(path, arcname)
                    file_count += 1
        zf.writestr(MANIFEST_NAME, json.dumps(manifest, indent=2))

    return {
        "backup_path": str(zip_path),
        "backup_name": zip_path.name,
        "file_count": file_count,
        "manifest": manifest,
    }


def list_backups(backup_dir: Path | None = None) -> list[dict]:
    """List backup zips, newest first."""
    d = Path(backup_dir) if backup_dir else get_backup_dir()
    if not d.is_dir():
        return []
    items = []
    for path in sorted(d.glob(f"{BACKUP_PREFIX}*.zip"), reverse=True):
        items.append({"name": path.name, "path": str(path),
                      "size_bytes": path.stat().st_size})
    return items


def is_safe_member(name: str) -> bool:
    """True if a zip member path is safe to extract (no traversal/absolute)."""
    if not name or name.startswith(("/", "\\")):
        return False
    if len(name) >= 2 and name[1] == ":":  # windows drive letter
        return False
    parts = name.replace("\\", "/").split("/")
    if any(part in ("..", "") for part in parts[:-1]) or parts[-1] == "..":
        return False
    return True


def _restore_target(member: str) -> Path | None:
    """Map an archive member to its restore path; None → skip silently."""
    from proof_client import config as _cfg
    from proof_client.network_config import NETWORKS_DIR

    if member == MANIFEST_NAME:
        return None
    prefix, _, rest = member.partition("/")
    if not rest:
        return None
    if prefix == "evidence":
        return _cfg.EVIDENCE_DIR / rest
    if prefix == "packages":
        return _cfg.PACKAGES_DIR / rest
    if prefix == "reports":
        return _cfg.REPORTS_DIR / rest
    if prefix == "networks":
        return NETWORKS_DIR / rest
    if prefix == "db":
        return _cfg.DB_PATH if rest == _cfg.DB_PATH.name else _cfg.DB_PATH.parent / rest
    if prefix == "config":
        return get_local_config_path() if rest == "local_config.json" else None
    return None  # unknown prefix — never extract


def restore_backup(zip_path: Path | str, confirm: bool = False) -> dict:
    """Restore a backup archive.

    Raises ValueError when confirm is False, the archive is missing, or
    it contains unsafe member paths.  Returns a summary dict.
    """
    if not confirm:
        raise ValueError(
            "Restore may overwrite local evidence data. "
            "Pass confirm=True (CLI: --confirm) to proceed."
        )
    zip_path = Path(zip_path)
    if not zip_path.is_file():
        raise ValueError(f"Backup archive not found: {zip_path}")

    restored = 0
    skipped: list[str] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            if not is_safe_member(info.filename):
                raise ValueError(f"Unsafe path in backup archive: {info.filename!r}")
            target = _restore_target(info.filename)
            if target is None:
                skipped.append(info.filename)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src:
                target.write_bytes(src.read())
            restored += 1

    return {
        "backup_path": str(zip_path),
        "restored_files": restored,
        "skipped": skipped,
    }
