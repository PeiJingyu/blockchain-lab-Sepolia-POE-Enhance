"""
test_stage16_release_metadata.py — Stage 16 test suite (release metadata)

Tests:
  1. Version consistency (version.py ↔ pyproject ↔ CHANGELOG ↔ README)
  2. Required release documents exist with required content
  3. Release scripts exist and are executable
  4. examples/ artifacts exist, validate, and contain no secrets
  5. check_versions.py passes

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m proof_client.test_stage16_release_metadata
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from proof_client.evidence_validator import validate_any
from proof_client.version import (
    APP_VERSION,
    EVIDENCE_MODEL_VERSION,
    SCHEMA_VERSION,
    VERIFICATION_STANDARD_VERSION,
    version_info,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PC_DIR = REPO_ROOT / "python-client"
EXAMPLES = REPO_ROOT / "examples"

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
    print(f"  📦 {title}")
    print(f"{'━'*60}")


# ══════════════════════════════════════════════════════════════════
# 1. Version consistency
# ══════════════════════════════════════════════════════════════════


def test_version_consistency():
    section("Version Consistency")

    check("T01 APP_VERSION is semver-like",
          bool(re.fullmatch(r"\d+\.\d+\.\d+", APP_VERSION)), APP_VERSION)
    check("T02 evidence model version is 1.0", EVIDENCE_MODEL_VERSION == "1.0")
    check("T03 schema version is 1.0", SCHEMA_VERSION == "1.0")
    check("T04 verification standard version is 1.0",
          VERIFICATION_STANDARD_VERSION == "1.0")

    pyproject = (PC_DIR / "pyproject.toml").read_text()
    m = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.MULTILINE)
    check("T05 pyproject version matches APP_VERSION",
          bool(m) and m.group(1) == APP_VERSION, m.group(1) if m else "missing")

    info = version_info()
    check("T06 version_info app_version", info["app_version"] == APP_VERSION)
    check("T07 version_info has all five fields",
          set(info) == {"app_name", "app_version", "evidence_model_version",
                        "schema_version", "verification_standard_version"})

    changelog = (REPO_ROOT / "CHANGELOG.md").read_text()
    check("T08 CHANGELOG has current version section",
          f"[{APP_VERSION}]" in changelog)
    readme = (REPO_ROOT / "README.md").read_text()
    check("T09 README references current version", APP_VERSION in readme)


# ══════════════════════════════════════════════════════════════════
# 2. Required documents
# ══════════════════════════════════════════════════════════════════


def test_required_docs():
    section("Required Release Documents")

    root_docs = ["CHANGELOG.md", "RELEASE_CHECKLIST.md", "SECURITY.md",
                 "INSTALL.md", "QUICKSTART.md", "ARCHITECTURE.md",
                 "ROADMAP.md", "README.md"]
    for i, name in enumerate(root_docs, start=10):
        check(f"T{i} {name} exists", (REPO_ROOT / name).is_file())

    stage_docs = ["v1_scope.md", "stage16_release_hardening.md",
                  "security_review_v0.16.0.md",
                  "evidence_model_consistency_review.md",
                  "install_verification_v0.16.0.md",
                  "blog_stage16_release_candidate.md"]
    for i, name in enumerate(stage_docs, start=18):
        check(f"T{i} docs/{name} exists", (REPO_ROOT / "docs" / name).is_file())

    security = (REPO_ROOT / "SECURITY.md").read_text()
    check("T24 SECURITY.md: no private key stored claim",
          "does not store your private key" in security)
    check("T25 SECURITY.md: 0.0.0.0 warning",
          "0.0.0.0" in security)
    check("T26 SECURITY.md: proof boundary stated",
          "prove hash registration" in security)

    scope = (REPO_ROOT / "docs" / "v1_scope.md").read_text()
    check("T27 v1 scope lists inclusions", "## What v1.0 Supports" in scope)
    check("T28 v1 scope lists exclusions",
          "## What v1.0 Does Not Support" in scope)
    check("T29 v1 scope lists limitations", "## Known Limitations" in scope)


# ══════════════════════════════════════════════════════════════════
# 3. Release scripts
# ══════════════════════════════════════════════════════════════════


def test_release_scripts():
    section("Release Scripts")

    scripts = REPO_ROOT / "scripts"
    for i, name in enumerate(
            ["run_all_tests.sh", "smoke_test.sh", "check_release_ready.sh"],
            start=30):
        path = scripts / name
        check(f"T{i} scripts/{name} exists and is executable",
              path.is_file() and os.access(path, os.X_OK))
    check("T33 scripts/check_versions.py exists",
          (scripts / "check_versions.py").is_file())

    runner = (scripts / "run_all_tests.sh").read_text()
    for i, suite in enumerate(
            ["test_stage16_release_metadata",
             "test_stage16_backup_restore_hardening",
             "test_stage16_security_review",
             "test_stage16_api_hardening",
             "test_stage16_dashboard_hardening"], start=34):
        check(f"T{i} run_all_tests includes {suite}", suite in runner)


# ══════════════════════════════════════════════════════════════════
# 4. Examples
# ══════════════════════════════════════════════════════════════════

_EXAMPLE_FILES = {
    "single_file/evidence.example.json": "single_file",
    "merkle_batch/batch_evidence.example.json": "merkle_batch",
    "merkle_batch/proofs/doc_a.txt.proof.json": "merkle_proof",
    "encrypted_ipfs/evidence.example.json": "encrypted_ipfs",
    "deployment/deployment_record.example.json": "deployment",
    "gas_study/gas_study.example.json": "gas_study",
}


def test_examples():
    section("Example Evidence Artifacts")

    check("T39 examples/README.md exists", (EXAMPLES / "README.md").is_file())

    n = 40
    for rel, expected_type in _EXAMPLE_FILES.items():
        path = EXAMPLES / rel
        if not path.is_file():
            fail(f"T{n} examples/{rel}", "missing")
            n += 2
            continue
        data = json.loads(path.read_text())
        result = validate_any(data)
        check(f"T{n} examples/{rel} validates", result["status"] == "valid",
              "; ".join(result.get("errors", [])) or "valid")
        check(f"T{n+1} classified as {expected_type}",
              result["evidence_type"] == expected_type,
              result["evidence_type"])
        n += 2

    # Secret hygiene: no key material or credential patterns anywhere.
    blob = ""
    for path in sorted(EXAMPLES.rglob("*")):
        if path.is_file():
            try:
                blob += path.read_text(errors="ignore")
            except OSError:
                pass
    check("T52 examples contain no PRIVATE_KEY assignment",
          "PRIVATE_KEY=" not in blob)
    check("T53 examples contain no JWT-looking token", "eyJhb" not in blob)
    check("T54 examples contain no .env content marker",
          "DOTENV" not in blob and "dotenv" not in blob)
    check("T55 example on-chain values are marked as mock",
          blob.lower().count("mock") >= 3)

    # The Merkle example must be genuinely recomputable.
    from proof_client.merkle_tree import get_merkle_root, sha256_file, verify_proof

    files_dir = EXAMPLES / "merkle_batch" / "files"
    batch = json.loads(
        (EXAMPLES / "merkle_batch" / "batch_evidence.example.json").read_text())
    leaf_hashes = [sha256_file(p) for p in sorted(files_dir.iterdir())]
    check("T56 merkle root recomputes from example files",
          get_merkle_root(leaf_hashes) == batch["merkle_root"])

    proof = json.loads(
        (EXAMPLES / "merkle_batch" / "proofs" / "doc_a.txt.proof.json").read_text())
    check("T57 example proof verifies against root",
          verify_proof(proof["file_hash"], proof["proof"], batch["merkle_root"]))


# ══════════════════════════════════════════════════════════════════
# 5. check_versions.py
# ══════════════════════════════════════════════════════════════════


def test_check_versions_script():
    section("check_versions.py")

    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "check_versions.py")],
        capture_output=True, text=True,
    )
    check("T58 check_versions.py exits 0", result.returncode == 0,
          (result.stdout + result.stderr).strip().splitlines()[-1]
          if (result.stdout or result.stderr) else "")
    check("T59 reports the current version", APP_VERSION in result.stdout)
    check("T60 no FAIL lines in output", "[FAIL]" not in result.stdout)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 16 Test Suite — Release Metadata                  ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_version_consistency()
    test_required_docs()
    test_release_scripts()
    test_examples()
    test_check_versions_script()

    total = _passed + _failed
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print(f"║  📊 Results: {_passed}/{total} passed, {_failed} failed")
    print("╚══════════════════════════════════════════════════════════╝")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
