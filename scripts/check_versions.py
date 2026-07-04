#!/usr/bin/env python3
"""check_versions.py — verify every version reference in the project agrees.

Checks:
  - proof_client/version.py APP_VERSION (source of truth)
  - pyproject.toml [project] version
  - CHANGELOG.md has a section for the current version
  - README.md mentions the current version
  - Evidence Model / Schema / Verification Standard versions (expected 1.0)
  - version_info() exposes all fields consistently

Run from the repository root (any interpreter with no extra deps):
  python3 scripts/check_versions.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PC = ROOT / "python-client"

EXPECTED_MODEL_VERSION = "1.0"

_failed = False


def report(ok: bool, label: str, value: str):
    global _failed
    print(f"[{'OK' if ok else 'FAIL'}] {label}: {value}")
    if not ok:
        _failed = True


def main() -> int:
    # Source of truth: proof_client/version.py
    version_py = (PC / "proof_client" / "version.py").read_text()
    m = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', version_py)
    if not m:
        print("[FAIL] APP_VERSION not found in proof_client/version.py")
        return 1
    app_version = m.group(1)
    report(True, "proof_client/version.py APP_VERSION", app_version)

    # pyproject.toml
    pyproject = (PC / "pyproject.toml").read_text()
    m = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.MULTILINE)
    pv = m.group(1) if m else "<missing>"
    report(pv == app_version, "pyproject.toml version", pv)

    # CHANGELOG.md
    changelog = ROOT / "CHANGELOG.md"
    if changelog.is_file():
        has = f"[{app_version}]" in changelog.read_text()
        report(has, "CHANGELOG.md section", f"[{app_version}]"
               if has else f"no [{app_version}] section")
    else:
        report(False, "CHANGELOG.md", "missing")

    # README.md
    readme = ROOT / "README.md"
    if readme.is_file():
        has = app_version in readme.read_text()
        report(has, "README.md version reference",
               app_version if has else f"{app_version} not mentioned")
    else:
        report(False, "README.md", "missing")

    # Evidence model versions (regex, no imports needed)
    model_py = (PC / "proof_client" / "evidence_model.py").read_text()
    for name in ("EVIDENCE_MODEL_VERSION", "SCHEMA_VERSION",
                 "VERIFICATION_STANDARD_VERSION"):
        m = re.search(rf'{name}\s*=\s*"([^"]+)"', model_py)
        v = m.group(1) if m else "<missing>"
        label = name.replace("_", " ").title()
        report(v == EXPECTED_MODEL_VERSION, label, v)

    # version_info() consistency (only when proof_client is importable)
    sys.path.insert(0, str(PC))
    try:
        from proof_client.version import version_info  # noqa: E402

        info = version_info()
        report(info["app_version"] == app_version,
               "version_info() app_version", info["app_version"])
        report(info["evidence_model_version"] == EXPECTED_MODEL_VERSION,
               "version_info() evidence_model_version",
               info["evidence_model_version"])
    except ImportError:
        print("[SKIP] version_info() import check (dependencies not installed)")

    print()
    if _failed:
        print(f"Version check FAILED for {app_version}.")
        return 1
    print(f"All version references agree: {app_version} "
          f"(evidence model {EXPECTED_MODEL_VERSION}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
