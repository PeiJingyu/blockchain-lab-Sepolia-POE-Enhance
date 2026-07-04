"""
test_stage17_v1_release.py — Stage 17 test suite (v1.0.0 release)

Tests:
  1. Version is 1.0.0 everywhere; model versions frozen at 1.0
  2. Release paperwork (LICENSE, MAINTENANCE.md, CHANGELOG, README, scope)
  3. Release validation documents exist with required content
  4. Release scripts wired up (doc links, runner, readiness gate)
  5. Explorer-URL regression from the real-chain validation (Issue #1)

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m proof_client.test_stage17_v1_release
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from proof_client.version import (
    APP_VERSION,
    EVIDENCE_MODEL_VERSION,
    SCHEMA_VERSION,
    VERIFICATION_STANDARD_VERSION,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PC_DIR = REPO_ROOT / "python-client"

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
    print(f"  🚀 {title}")
    print(f"{'━'*60}")


# ══════════════════════════════════════════════════════════════════
# 1. Version 1.0.0
# ══════════════════════════════════════════════════════════════════


def test_version():
    section("Version 1.0.0")

    check("T01 APP_VERSION is 1.0.0", APP_VERSION == "1.0.0", APP_VERSION)
    check("T02 APP_VERSION is strict semver",
          bool(re.fullmatch(r"\d+\.\d+\.\d+", APP_VERSION)))
    check("T03 evidence model frozen at 1.0", EVIDENCE_MODEL_VERSION == "1.0")
    check("T04 schema frozen at 1.0", SCHEMA_VERSION == "1.0")
    check("T05 verification standard frozen at 1.0",
          VERIFICATION_STANDARD_VERSION == "1.0")

    pyproject = (PC_DIR / "pyproject.toml").read_text()
    m = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.MULTILINE)
    check("T06 pyproject at 1.0.0", bool(m) and m.group(1) == APP_VERSION,
          m.group(1) if m else "missing")


# ══════════════════════════════════════════════════════════════════
# 2. Release paperwork
# ══════════════════════════════════════════════════════════════════


def test_paperwork():
    section("Release Paperwork")

    license_path = REPO_ROOT / "LICENSE"
    check("T07 LICENSE file exists", license_path.is_file())
    lic = license_path.read_text() if license_path.is_file() else ""
    check("T08 LICENSE is MIT", "MIT License" in lic)
    check("T09 LICENSE names the copyright holder",
          "Copyright (c) 2026 Jeremy-Pei" in lic)
    check("T10 LICENSE has the warranty disclaimer",
          'PROVIDED "AS IS"' in lic)

    maint_path = REPO_ROOT / "MAINTENANCE.md"
    check("T11 MAINTENANCE.md exists", maint_path.is_file())
    maint = maint_path.read_text() if maint_path.is_file() else ""
    check("T12 maintenance states SemVer", "Semantic Versioning" in maint)
    check("T13 maintenance has evidence compatibility promise",
          "Evidence Compatibility Promise" in maint)
    check("T14 promise covers the whole 1.x series",
          "1.x" in maint and "backup" in maint)
    maint_flat = " ".join(maint.split())
    check("T15 schema evolution is add-only",
          "adds" in maint_flat and "never removes" in maint_flat)

    changelog = (REPO_ROOT / "CHANGELOG.md").read_text()
    check("T16 CHANGELOG has [1.0.0] section", "[1.0.0]" in changelog)
    check("T17 CHANGELOG [1.0.0] records the explorer fix",
          "explorer" in changelog.lower())
    check("T18 CHANGELOG Unreleased points at ROADMAP",
          "ROADMAP.md" in changelog.split("## [1.0.0]")[0])

    readme = (REPO_ROOT / "README.md").read_text()
    check("T19 README announces Version 1.0.0", "Version 1.0.0" in readme)
    check("T20 README RC version line removed",
          "Version 0.16.0" not in readme)
    check("T21 README links LICENSE", "](LICENSE)" in readme)
    check("T22 README links MAINTENANCE.md", "MAINTENANCE.md" in readme)

    scope = (REPO_ROOT / "docs" / "v1_scope.md").read_text()
    check("T23 v1 scope marked FROZEN", "FROZEN" in scope)
    check("T24 scope names the v1.0.0 release", "v1.0.0 was released" in scope)


# ══════════════════════════════════════════════════════════════════
# 3. Release validation documents
# ══════════════════════════════════════════════════════════════════


def test_validation_docs():
    section("Release Validation Documents")

    crit_path = REPO_ROOT / "docs" / "v1_release_criteria.md"
    check("T25 release criteria exist", crit_path.is_file())
    crit = crit_path.read_text() if crit_path.is_file() else ""
    check("T26 criteria cover stability/validation/engineering/scope",
          all(h in crit for h in ("## Stability", "## Validation",
                                  "## Release Engineering",
                                  "## Scope Discipline")))
    check("T27 no unchecked criteria remain", "- [ ]" not in crit)

    val_path = REPO_ROOT / "docs" / "release_validation_v1.0.0.md"
    check("T28 validation record exists", val_path.is_file())
    val = val_path.read_text() if val_path.is_file() else ""
    check("T29 validation ran on a real chain", "Anvil" in val)
    check("T30 validation records real tx hashes",
          bool(re.search(r"0x[0-9a-f]{8}", val)))
    check("T31 validation includes a negative (tamper) test",
          "Tampered" in val or "tamper" in val)
    check("T32 validation documents issues and resolutions",
          "## Issues Found" in val)
    check("T33 validation states the Sepolia gap honestly",
          "Sepolia" in val and "not re-run" in val)

    for i, name in enumerate(
            ["demo_walkthrough.md", "project_retrospective_v1.md",
             "stage17_v1_release.md", "blog_stage17_v1_release.md",
             ], start=34):
        check(f"T{i} docs/{name} exists",
              (REPO_ROOT / "docs" / name).is_file())

    demo = (REPO_ROOT / "docs" / "demo_walkthrough.md").read_text()
    check("T38 demo has a fallback plan", "Fallback" in demo)
    retro = (REPO_ROOT / "docs" / "project_retrospective_v1.md").read_text()
    check("T39 retrospective covers all 17 stages", "17" in retro
          and "Stage" in retro)


# ══════════════════════════════════════════════════════════════════
# 4. Release scripts wiring
# ══════════════════════════════════════════════════════════════════


def test_scripts():
    section("Release Scripts Wiring")

    links = REPO_ROOT / "scripts" / "check_doc_links.py"
    check("T40 check_doc_links.py exists and is executable",
          links.is_file() and os.access(links, os.X_OK))
    result = subprocess.run([sys.executable, str(links)],
                            capture_output=True, text=True)
    check("T41 all relative doc links resolve", result.returncode == 0,
          result.stdout.strip().splitlines()[-1] if result.stdout else "")

    runner = (REPO_ROOT / "scripts" / "run_all_tests.sh").read_text()
    check("T42 run_all_tests includes Stage 17 suite",
          "test_stage17_v1_release" in runner)

    gate = (REPO_ROOT / "scripts" / "check_release_ready.sh").read_text()
    check("T43 release gate requires LICENSE", "LICENSE" in gate)
    check("T44 release gate requires MAINTENANCE.md", "MAINTENANCE.md" in gate)
    check("T45 release gate runs the doc link check",
          "check_doc_links.py" in gate)


# ══════════════════════════════════════════════════════════════════
# 5. Explorer-URL regression (release validation Issue #1)
# ══════════════════════════════════════════════════════════════════


def test_explorer_url_regression():
    section("Explorer URL Regression (Issue #1)")

    from proof_client.merkle_evidence import (
        BatchEvidence,
        MerkleLeaf,
        write_proof_json,
    )
    from proof_client.merkle_tree import get_merkle_root, sha256_bytes_hex

    leaf_hashes = [sha256_bytes_hex(b"a"), sha256_bytes_hex(b"b")]
    root = get_merkle_root(leaf_hashes)
    leaf = MerkleLeaf(index=0, relative_path="a.txt", file_name="a.txt",
                      file_size_bytes=1, file_hash=leaf_hashes[0])
    tx = {"tx_hash": "ab" * 32}

    def _proof_for(evidence):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_proof_json(Path(tmp), leaf, root, "batch_x",
                                    leaf_hashes, tx_result=tx,
                                    evidence=evidence)
            return json.loads(path.read_text())

    anvil_like = BatchEvidence(
        batch_id="batch_x", merkle_root=root, file_count=2,
        network="Anvil Local", network_key="anvil", chain_id=31337,
        explorer_base_url="", explorer_url="",
    )
    proof = _proof_for(anvil_like)
    check("T46 explorer-less network → empty proof explorer_url",
          proof["explorer_url"] == "", repr(proof["explorer_url"]))
    check("T47 no foreign explorer host leaks into proof",
          "etherscan" not in json.dumps(proof))
    check("T48 proof still carries the right network",
          proof["network_key"] == "anvil" and proof["chain_id"] == 31337)

    sepolia_like = BatchEvidence(
        batch_id="batch_x", merkle_root=root, file_count=2,
        network="Ethereum Sepolia", network_key="sepolia",
        chain_id=11155111,
        explorer_base_url="https://sepolia.etherscan.io", explorer_url="",
    )
    proof = _proof_for(sepolia_like)
    check("T49 explorer network builds URL from its own base",
          proof["explorer_url"] ==
          "https://sepolia.etherscan.io/tx/0x" + "ab" * 32)

    preset = BatchEvidence(
        batch_id="batch_x", merkle_root=root, file_count=2,
        network_key="sepolia", chain_id=11155111,
        explorer_base_url="https://sepolia.etherscan.io",
        explorer_url="https://sepolia.etherscan.io/tx/0xpreset",
    )
    proof = _proof_for(preset)
    check("T50 evidence's own explorer_url wins when set",
          proof["explorer_url"].endswith("0xpreset"))

    # Legacy path (no evidence object) keeps the historical fallback.
    proof = _proof_for(None)
    check("T51 legacy no-config path unchanged",
          proof["explorer_url"].startswith("https://sepolia.etherscan.io"))

    # Source-level guard on the batch CLI fix.
    src = (PC_DIR / "proof_client" / "batch_merkle_register.py").read_text()
    check("T52 batch CLI never borrows another network's explorer",
          "never fall back" in src)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 17 Test Suite — v1.0.0 Release                    ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_version()
    test_paperwork()
    test_validation_docs()
    test_scripts()
    test_explorer_url_regression()

    total = _passed + _failed
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print(f"║  📊 Results: {_passed}/{total} passed, {_failed} failed")
    print("╚══════════════════════════════════════════════════════════╝")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
