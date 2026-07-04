"""
test_stage15_backup_restore.py — Stage 15 test suite (backup / restore)

Tests:
  1. Backup creation, contents and manifest
  2. Secret exclusion (.env never archived)
  3. list_backups()
  4. Restore confirmation guard
  5. Restore round-trip
  6. Path traversal protection

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m proof_client.test_stage15_backup_restore
"""

import contextlib
import json
import os
import sys
import tempfile
import zipfile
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
    print(f"  💾 {title}")
    print(f"{'━'*60}")


@contextlib.contextmanager
def sandbox():
    """Isolated data dirs + app home for backup/restore tests.

    Yields (root, dirs) where dirs maps prefix → live source directory.
    """
    from proof_client import config as _cfg
    from proof_client import network_config as _nc

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        evidence = root / "evidence"
        packages = root / "packages"
        reports = root / "reports"
        networks = root / "networks"
        db_path = root / "evidence.db"
        for d in (evidence, packages, reports, networks):
            d.mkdir()

        # sample data
        (evidence / "sample_evidence.json").write_text('{"file_hash": "0xab"}')
        (evidence / "batches").mkdir()
        (evidence / "batches" / "batch_x.json").write_text('{"batch_id": "x"}')
        (packages / "pkg.zip").write_bytes(b"PK\x05\x06" + b"\0" * 18)
        (reports / "report.md").write_text("# report")
        (networks / "sepolia.json").write_text('{"network_key": "sepolia"}')
        db_path.write_bytes(b"SQLite format 3\x00")

        # secrets that must never be archived
        (evidence / ".env").write_text("PRIVATE_KEY=0xdeadbeef")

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
            }


# ══════════════════════════════════════════════════════════════════
# 1. Backup creation
# ══════════════════════════════════════════════════════════════════


def test_create_backup():
    section("Backup Creation")
    from proof_client.backup_restore import (
        BACKUP_PREFIX,
        MANIFEST_NAME,
        create_backup,
    )

    with sandbox() as (root, dirs):
        result = create_backup()
        zip_path = Path(result["backup_path"])

        check("T01 backup zip created", zip_path.is_file())
        check("T02 name has poe_backup_ prefix",
              zip_path.name.startswith(BACKUP_PREFIX))
        check("T03 lands in app home backups dir",
              zip_path.parent == root / "poe-home" / "backups")
        check("T04 reports file count", result["file_count"] >= 6)

        names = zipfile.ZipFile(zip_path).namelist()
        check("T05 includes evidence json",
              "evidence/sample_evidence.json" in names)
        check("T06 includes nested batch evidence",
              "evidence/batches/batch_x.json" in names)
        check("T07 includes packages", "packages/pkg.zip" in names)
        check("T08 includes reports", "reports/report.md" in names)
        check("T09 includes SQLite db", "db/evidence.db" in names)
        check("T10 includes networks", "networks/sepolia.json" in names)
        check("T11 includes local_config.json",
              "config/local_config.json" in names)
        check("T12 includes manifest", MANIFEST_NAME in names)

        with zipfile.ZipFile(zip_path) as zf:
            manifest = json.loads(zf.read(MANIFEST_NAME))
        check("T13 manifest backup_version", manifest["backup_version"] == "1.0")
        from proof_client.version import APP_VERSION
        check("T14 manifest app_version", manifest["app_version"] == APP_VERSION)
        check("T15 manifest has created_at_utc", "created_at_utc" in manifest)
        check("T16 manifest lists included dirs",
              "evidence" in manifest["included_dirs"]
              and "db" in manifest["included_dirs"])
        check("T17 manifest lists exclusions",
              ".env" in manifest["excluded"]
              and "PRIVATE_KEY" in manifest["excluded"])

        # explicit output dir override
        out = root / "elsewhere"
        result2 = create_backup(output_dir=out)
        check("T18 output_dir override honoured",
              Path(result2["backup_path"]).parent == out)


def test_backup_excludes_secrets():
    section("Backup Excludes Secrets")
    from proof_client.backup_restore import create_backup

    with sandbox() as (root, dirs):
        result = create_backup()
        with zipfile.ZipFile(result["backup_path"]) as zf:
            names = zf.namelist()
            blob = b"".join(zf.read(n) for n in names)

        check("T19 no .env member in archive",
              not any(n.endswith(".env") for n in names))
        check("T20 private key value not in archive",
              b"0xdeadbeef" not in blob)
        check("T21 no uploads/ member", not any("uploads" in n for n in names))
        check("T22 no tmp/ member",
              not any(n.startswith("tmp/") for n in names))


# ══════════════════════════════════════════════════════════════════
# 2. list_backups
# ══════════════════════════════════════════════════════════════════


def test_list_backups():
    section("list_backups()")
    from proof_client.backup_restore import create_backup, list_backups

    with sandbox() as (root, dirs):
        check("T23 empty before any backup", list_backups() == [])
        created = create_backup()
        items = list_backups()
        check("T24 lists the created backup",
              len(items) == 1 and items[0]["name"] == created["backup_name"])
        check("T25 entries carry size_bytes", items[0]["size_bytes"] > 0)
        check("T26 nonexistent dir returns empty list",
              list_backups(root / "nope") == [])


# ══════════════════════════════════════════════════════════════════
# 3. Restore guard + round-trip
# ══════════════════════════════════════════════════════════════════


def test_restore_guard():
    section("Restore Confirmation Guard")
    from proof_client.backup_restore import create_backup, restore_backup

    with sandbox() as (root, dirs):
        created = create_backup()
        try:
            restore_backup(created["backup_path"])
            fail("T27 restore without confirm raises", "no exception")
        except ValueError as exc:
            check("T27 restore without confirm raises", True)
            check("T28 error mentions overwrite risk",
                  "overwrite" in str(exc).lower())

        try:
            restore_backup(root / "missing.zip", confirm=True)
            fail("T29 missing archive raises", "no exception")
        except ValueError:
            ok("T29 missing archive raises")


def test_restore_roundtrip():
    section("Restore Round-Trip")
    from proof_client.backup_restore import create_backup, restore_backup

    with sandbox() as (root, dirs):
        created = create_backup()

        # damage the live data
        (dirs["evidence"] / "sample_evidence.json").unlink()
        (dirs["reports"] / "report.md").write_text("corrupted")
        dirs["db"].unlink()

        result = restore_backup(created["backup_path"], confirm=True)
        check("T30 reports restored file count", result["restored_files"] >= 6)
        check("T31 deleted evidence restored",
              (dirs["evidence"] / "sample_evidence.json").is_file())
        check("T32 corrupted report restored",
              (dirs["reports"] / "report.md").read_text() == "# report")
        check("T33 database restored", dirs["db"].is_file())
        check("T34 nested batch evidence restored",
              (dirs["evidence"] / "batches" / "batch_x.json").is_file())
        check("T35 manifest itself not extracted",
              "backup_manifest.json" in result["skipped"])


# ══════════════════════════════════════════════════════════════════
# 4. Path traversal protection
# ══════════════════════════════════════════════════════════════════


def test_path_safety():
    section("Path Traversal Protection")
    from proof_client.backup_restore import is_safe_member, restore_backup

    check("T36 accepts normal member", is_safe_member("evidence/a.json"))
    check("T37 accepts nested member", is_safe_member("evidence/batches/b.json"))
    check("T38 rejects absolute path", not is_safe_member("/etc/passwd"))
    check("T39 rejects backslash absolute", not is_safe_member("\\evil"))
    check("T40 rejects parent traversal", not is_safe_member("../evil.txt"))
    check("T41 rejects embedded traversal",
          not is_safe_member("evidence/../../evil.txt"))
    check("T42 rejects windows drive letter", not is_safe_member("C:\\evil"))
    check("T43 rejects empty name", not is_safe_member(""))

    with sandbox() as (root, dirs):
        evil_zip = root / "evil.zip"
        with zipfile.ZipFile(evil_zip, "w") as zf:
            zf.writestr("evidence/ok.json", "{}")
            zf.writestr("../../evil.txt", "pwned")
        try:
            restore_backup(evil_zip, confirm=True)
            fail("T44 unsafe zip rejected", "no exception")
        except ValueError as exc:
            check("T44 unsafe zip rejected", "Unsafe path" in str(exc))
        check("T45 traversal payload not written",
              not (root.parent / "evil.txt").exists())

        unknown_zip = root / "unknown.zip"
        with zipfile.ZipFile(unknown_zip, "w") as zf:
            zf.writestr("surprise/evil.py", "x = 1")
            zf.writestr("evidence/fine.json", "{}")
        result = restore_backup(unknown_zip, confirm=True)
        check("T46 unknown prefix skipped, not extracted",
              "surprise/evil.py" in result["skipped"])
        check("T47 known prefix in same zip still restored",
              (dirs["evidence"] / "fine.json").is_file())

        config_zip = root / "config.zip"
        with zipfile.ZipFile(config_zip, "w") as zf:
            zf.writestr("config/other_file.json", "{}")
        result = restore_backup(config_zip, confirm=True)
        check("T48 config restore limited to local_config.json",
              result["restored_files"] == 0)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 15 Test Suite — Backup & Restore                  ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_create_backup()
    test_backup_excludes_secrets()
    test_list_backups()
    test_restore_guard()
    test_restore_roundtrip()
    test_path_safety()

    total = _passed + _failed
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print(f"║  📊 Results: {_passed}/{total} passed, {_failed} failed")
    print("╚══════════════════════════════════════════════════════════╝")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
