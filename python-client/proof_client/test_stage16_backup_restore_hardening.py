"""
test_stage16_backup_restore_hardening.py — Stage 16 backup/restore hardening

Extends the Stage 15 coverage with release-grade checks:
  1. Manifest completeness
  2. Secret exclusion by content scan (.env variants, key material)
  3. Scratch-dir exclusion (uploads/, tmp/, api_tmp/)
  4. Confirmation guards
  5. Zip-slip variants (traversal, absolute, drive letters, embedded)
  6. Restore into an empty app home
  7. Unknown-prefix skipping and data preservation

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m proof_client.test_stage16_backup_restore_hardening
"""

import contextlib
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import patch

from proof_client.version import APP_VERSION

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
    print(f"  🔒 {title}")
    print(f"{'━'*60}")


_SECRET = "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"


@contextlib.contextmanager
def sandbox():
    """Isolated data dirs + app home, seeded with data AND secrets."""
    from proof_client import config as _cfg
    from proof_client import network_config as _nc

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        evidence = root / "evidence"
        packages = root / "packages"
        reports = root / "reports"
        networks = root / "networks"
        uploads = root / "uploads"
        db_path = root / "evidence.db"
        for d in (evidence, packages, reports, networks, uploads):
            d.mkdir()

        (evidence / "record.json").write_text('{"file_hash": "0xab"}')
        (evidence / "batches").mkdir()
        (evidence / "batches" / "batch.json").write_text('{"batch_id": "b"}')
        (packages / "pkg.zip").write_bytes(b"PK\x05\x06" + b"\0" * 18)
        (reports / "report.md").write_text("# report")
        (networks / "sepolia.json").write_text('{"network_key": "sepolia"}')
        db_path.write_bytes(b"SQLite format 3\x00")

        # Secrets planted in several locations — none may be archived.
        (evidence / ".env").write_text(f"PRIVATE_KEY={_SECRET}")
        (evidence / "batches" / ".env.local").write_text(f"PRIVATE_KEY={_SECRET}")
        (reports / ".env.example").write_text("PRIVATE_KEY=placeholder")
        (uploads / "upload.bin").write_bytes(b"uploaded scratch data")

        app_home = root / "poe-home"
        with patch.dict(os.environ, {"POE_APP_HOME": str(app_home)}), \
             patch.object(_cfg, "EVIDENCE_DIR", evidence), \
             patch.object(_cfg, "PACKAGES_DIR", packages), \
             patch.object(_cfg, "REPORTS_DIR", reports), \
             patch.object(_cfg, "DB_PATH", db_path), \
             patch.object(_nc, "NETWORKS_DIR", networks):
            from proof_client.app_config import default_local_config, save_local_config

            save_local_config(default_local_config())
            yield root, {
                "evidence": evidence, "packages": packages,
                "reports": reports, "networks": networks, "db": db_path,
                "uploads": uploads,
            }


# ══════════════════════════════════════════════════════════════════
# 1. Manifest completeness
# ══════════════════════════════════════════════════════════════════


def test_manifest():
    section("Backup Manifest Completeness")
    from proof_client.backup_restore import MANIFEST_NAME, create_backup

    with sandbox() as (root, dirs):
        result = create_backup()
        with zipfile.ZipFile(result["backup_path"]) as zf:
            names = zf.namelist()
            manifest = json.loads(zf.read(MANIFEST_NAME))

        check("T01 manifest present in zip", MANIFEST_NAME in names)
        check("T02 manifest backup_version present",
              bool(manifest.get("backup_version")))
        check("T03 manifest app_version matches release",
              manifest.get("app_version") == APP_VERSION)
        check("T04 manifest created_at_utc present",
              "created_at_utc" in manifest)
        check("T05 manifest lists included dirs",
              set(manifest.get("included_dirs", [])) >=
              {"evidence", "packages", "reports", "db", "networks", "config"})
        check("T06 manifest documents exclusions",
              ".env" in manifest.get("excluded", [])
              and "PRIVATE_KEY" in manifest.get("excluded", []))
        check("T07 result reports file count", result["file_count"] >= 6)


# ══════════════════════════════════════════════════════════════════
# 2. Secret exclusion by content scan
# ══════════════════════════════════════════════════════════════════


def test_secret_exclusion():
    section("Secret Exclusion (content scan)")
    from proof_client.backup_restore import create_backup

    with sandbox() as (root, dirs):
        result = create_backup()
        with zipfile.ZipFile(result["backup_path"]) as zf:
            names = zf.namelist()
            blob = b"".join(zf.read(n) for n in names)

        check("T08 no .env member", not any(n.endswith(".env") for n in names))
        check("T09 no .env.local member",
              not any(n.endswith(".env.local") for n in names))
        check("T10 no .env.example member",
              not any(n.endswith(".env.example") for n in names))
        check("T11 planted private key not in archive bytes",
              _SECRET.encode() not in blob)
        check("T12 'PRIVATE_KEY=' not in archive bytes",
              b"PRIVATE_KEY=" not in blob)
        check("T13 no uploads/ member",
              not any(n.startswith("uploads/") or "/uploads/" in n for n in names))
        check("T14 no tmp/ member",
              not any(n.startswith(("tmp/", "api_tmp/")) for n in names))
        check("T15 uploaded scratch content not in archive",
              b"uploaded scratch data" not in blob)


# ══════════════════════════════════════════════════════════════════
# 3. Confirmation guards
# ══════════════════════════════════════════════════════════════════


def test_confirmation_guards():
    section("Confirmation Guards")
    from proof_client.backup_restore import create_backup, restore_backup

    with sandbox() as (root, dirs):
        created = create_backup()

        try:
            restore_backup(created["backup_path"])
            fail("T16 restore without confirm raises", "no exception")
        except ValueError as exc:
            check("T16 restore without confirm raises", True)
            check("T17 error explains overwrite risk",
                  "overwrite" in str(exc).lower())
            check("T18 error names the confirm flag", "confirm" in str(exc).lower())

        try:
            restore_backup(created["backup_path"], confirm=False)
            fail("T19 confirm=False also refused", "no exception")
        except ValueError:
            ok("T19 confirm=False also refused")

        # CLI surface: poe-app restore refuses without --confirm.
        from proof_client.app_cli import cmd_restore

        class _Args:
            backup = created["backup_path"]
            confirm = False

        rc = cmd_restore(_Args())
        check("T20 CLI restore without --confirm exits non-zero", rc == 1)


# ══════════════════════════════════════════════════════════════════
# 4. Zip-slip variants
# ══════════════════════════════════════════════════════════════════

_EVIL_MEMBERS = [
    ("../../evil.txt", "parent traversal"),
    ("/absolute/evil.txt", "absolute path"),
    ("C:\\evil.txt", "windows drive letter"),
    ("evidence/../../evil.txt", "embedded traversal"),
    ("\\\\server\\share\\evil.txt", "UNC path"),
]


def test_zip_slip():
    section("Zip-Slip Protection")
    from proof_client.backup_restore import is_safe_member, restore_backup

    n = 21
    for member, label in _EVIL_MEMBERS:
        check(f"T{n} is_safe_member rejects {label}",
              not is_safe_member(member), member)
        n += 1

    check("T26 accepts normal nested member",
          is_safe_member("evidence/batches/batch.json"))

    with sandbox() as (root, dirs):
        n = 27
        for member, label in _EVIL_MEMBERS:
            evil = root / f"evil_{n}.zip"
            with zipfile.ZipFile(evil, "w") as zf:
                zf.writestr("evidence/ok.json", "{}")
                zf.writestr(member, "pwned")
            try:
                restore_backup(evil, confirm=True)
                fail(f"T{n} archive with {label} rejected", "no exception")
            except ValueError as exc:
                check(f"T{n} archive with {label} rejected",
                      "Unsafe path" in str(exc))
            n += 1
        check("T32 no traversal payload escaped the sandbox",
              not (root.parent / "evil.txt").exists()
              and not Path("/absolute/evil.txt").exists())


# ══════════════════════════════════════════════════════════════════
# 5. Restore into empty home + preservation
# ══════════════════════════════════════════════════════════════════


def test_restore_empty_home():
    section("Restore into Empty App Home")
    import shutil

    from proof_client.backup_restore import create_backup, restore_backup

    with sandbox() as (root, dirs):
        created = create_backup()
        backup_copy = root / "kept_backup.zip"
        shutil.copy(created["backup_path"], backup_copy)

        # Wipe all live evidence data (simulate a brand-new machine).
        for key in ("evidence", "packages", "reports", "networks"):
            shutil.rmtree(dirs[key])
            dirs[key].mkdir()
        dirs["db"].unlink()

        result = restore_backup(backup_copy, confirm=True)
        check("T33 restore succeeds into empty home",
              result["restored_files"] >= 6)
        check("T34 evidence json restored",
              (dirs["evidence"] / "record.json").is_file())
        check("T35 nested batch restored",
              (dirs["evidence"] / "batches" / "batch.json").is_file())
        check("T36 database restored", dirs["db"].is_file())
        check("T37 networks restored",
              (dirs["networks"] / "sepolia.json").is_file())
        check("T38 manifest not extracted as a file",
              "backup_manifest.json" in result["skipped"])
        check("T39 no .env resurrected by restore",
              not (dirs["evidence"] / ".env").exists())


def test_skip_and_preserve():
    section("Unknown Prefixes Skipped, Existing Data Preserved")
    from proof_client.backup_restore import restore_backup

    with sandbox() as (root, dirs):
        keep = dirs["evidence"] / "not_in_backup.json"
        keep.write_text('{"keep": true}')

        mixed = root / "mixed.zip"
        with zipfile.ZipFile(mixed, "w") as zf:
            zf.writestr("evidence/from_backup.json", "{}")
            zf.writestr("surprise/evil.py", "x = 1")
            zf.writestr("config/other.json", "{}")

        result = restore_backup(mixed, confirm=True)
        check("T40 unknown prefix skipped",
              "surprise/evil.py" in result["skipped"])
        check("T41 skipped entries reported to caller",
              len(result["skipped"]) >= 1)
        check("T42 known prefix still restored",
              (dirs["evidence"] / "from_backup.json").is_file())
        check("T43 config restore limited to local_config.json",
              not any("other.json" in str(p)
                      for p in (root / "poe-home").rglob("*")))
        check("T44 pre-existing data untouched",
              keep.is_file() and json.loads(keep.read_text())["keep"] is True)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 16 Test Suite — Backup/Restore Hardening          ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_manifest()
    test_secret_exclusion()
    test_confirmation_guards()
    test_zip_slip()
    test_restore_empty_home()
    test_skip_and_preserve()

    total = _passed + _failed
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print(f"║  📊 Results: {_passed}/{total} passed, {_failed} failed")
    print("╚══════════════════════════════════════════════════════════╝")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
