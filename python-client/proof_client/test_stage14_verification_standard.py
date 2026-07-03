"""
test_stage14_verification_standard.py — Stage 14 test suite
(programmatic verification standard)

Tests:
  1. verify_single_file_standard (pass, tampered file, missing files)
  2. verify_ipfs_standard
  3. verify_encrypted_ipfs_standard
  4. verify_merkle_standard (real tree, tampering)
  5. verify_deployment_standard
  6. verify_package_standard (real exported package, tampering)

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m proof_client.test_stage14_verification_standard
"""

import hashlib
import json
import sys
import tempfile
from pathlib import Path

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
    print(f"  🧪 {title}")
    print(f"{'━'*60}")


_TMP = Path(tempfile.mkdtemp(prefix="stage14_std_"))
_ADDR = "0x" + "12" * 20
_TX = "0x" + "ee" * 32


def _sha(data: bytes) -> str:
    return "0x" + hashlib.sha256(data).hexdigest()


def _write_json(path: Path, data: dict) -> Path:
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


def _checks_by_name(result: dict) -> dict:
    return {c["name"]: c for c in result["checks"]}


# ══════════════════════════════════════════════════════════════════
# 1. Single-file standard
# ══════════════════════════════════════════════════════════════════


def test_single_file_standard():
    section("Single-file Verification Standard")
    from proof_client.verification_standard import verify_single_file_standard

    f = _TMP / "work.txt"
    f.write_bytes(b"the great novel")
    evidence = {
        "file_name": "work.txt", "file_hash": _sha(b"the great novel"),
        "uri": "poe://work", "tx_hash": "ee" * 32, "block_number": 5,
        "network_key": "sepolia", "chain_id": 11155111,
        "evidence_model_version": "1.0",
    }
    ev = _write_json(_TMP / "ev_single.json", evidence)

    r = verify_single_file_standard(f, ev)
    check("T01 matching file passes", r["status"] == "passed",
          str([c for c in r["checks"] if not c["passed"]]))
    check("T02 report names the standard",
          r["standard"] == "Verification Standard v1.0")
    check("T03 file_hash_matches check present",
          _checks_by_name(r)["file_hash_matches"]["passed"])
    check("T04 what_is_proven populated on pass",
          len(r["what_is_proven"]) >= 2)
    check("T05 what_is_not_proven always populated",
          len(r["what_is_not_proven"]) >= 2)

    tampered = _TMP / "tampered.txt"
    tampered.write_bytes(b"the great novel EDITED")
    r = verify_single_file_standard(tampered, ev)
    check("T06 tampered file fails", r["status"] == "failed")
    check("T07 failing check identifies hash mismatch",
          not _checks_by_name(r)["file_hash_matches"]["passed"])
    check("T08 what_is_proven empty on failure", r["what_is_proven"] == [])
    check("T09 what_is_not_proven still shown on failure",
          len(r["what_is_not_proven"]) >= 2)

    r = verify_single_file_standard(_TMP / "missing.txt", ev)
    check("T10 missing file fails with file_exists check",
          r["status"] == "failed"
          and not _checks_by_name(r)["file_exists"]["passed"])

    r = verify_single_file_standard(f, _TMP / "missing_ev.json")
    check("T11 missing evidence JSON fails", r["status"] == "failed")

    no_tx = dict(evidence)
    no_tx["tx_hash"] = ""
    ev_no_tx = _write_json(_TMP / "ev_no_tx.json", no_tx)
    r = verify_single_file_standard(f, ev_no_tx)
    check("T12 record without tx hash cannot pass",
          r["status"] == "failed"
          and not _checks_by_name(r)["onchain_reference_present"]["passed"])


# ══════════════════════════════════════════════════════════════════
# 2. IPFS standard
# ══════════════════════════════════════════════════════════════════


def test_ipfs_standard():
    section("IPFS Verification Standard")
    from proof_client.verification_standard import verify_ipfs_standard

    f = _TMP / "photo.bin"
    f.write_bytes(b"pixels")
    h = _sha(b"pixels")
    evidence = {
        "file_name": "photo.bin", "file_hash": h, "uri": "ipfs://bafyphoto",
        "tx_hash": "aa" * 32, "network_key": "sepolia",
        "ipfs_cid": "bafyphoto", "ipfs_uri": "ipfs://bafyphoto",
        "ipfs_sha256": h, "evidence_model_version": "1.0",
    }
    ev = _write_json(_TMP / "ev_ipfs.json", evidence)

    r = verify_ipfs_standard(f, ev)
    check("T13 valid IPFS evidence passes", r["status"] == "passed",
          str([c for c in r["checks"] if not c["passed"]]))
    checks = _checks_by_name(r)
    check("T14 CID presence checked", checks["ipfs_cid_present"]["passed"])
    check("T15 URI consistency checked",
          checks["ipfs_uri_consistent"]["passed"])
    check("T16 content hash cross-checked",
          checks["ipfs_content_hash_matches"]["passed"])

    bad_uri = {**evidence, "ipfs_uri": "ipfs://different"}
    ev_bad = _write_json(_TMP / "ev_ipfs_bad.json", bad_uri)
    r = verify_ipfs_standard(f, ev_bad)
    check("T17 mismatched ipfs_uri fails",
          not _checks_by_name(r)["ipfs_uri_consistent"]["passed"])

    wrong_content = {**evidence, "ipfs_sha256": _sha(b"other")}
    ev_wc = _write_json(_TMP / "ev_ipfs_wc.json", wrong_content)
    r = verify_ipfs_standard(f, ev_wc)
    check("T18 IPFS content hash mismatch fails",
          not _checks_by_name(r)["ipfs_content_hash_matches"]["passed"])


# ══════════════════════════════════════════════════════════════════
# 3. Encrypted IPFS standard
# ══════════════════════════════════════════════════════════════════


def test_encrypted_ipfs_standard():
    section("Encrypted IPFS Verification Standard")
    from proof_client.verification_standard import (
        verify_encrypted_ipfs_standard,
    )

    plain = _TMP / "secret.txt"
    plain.write_bytes(b"secret content")
    cipher = _TMP / "secret.txt.enc"
    cipher.write_bytes(b"ciphertext-bytes")

    evidence = {
        "file_name": "secret.txt", "file_hash": _sha(b"secret content"),
        "uri": "ipfs://bafyenc", "tx_hash": "bb" * 32,
        "network_key": "sepolia", "is_encrypted": True,
        "encryption_algorithm": "AES-256-GCM",
        "encryption_kdf": "PBKDF2-HMAC-SHA256",
        "encryption_salt_hex": "aa11", "encryption_nonce_hex": "bb22",
        "encrypted_file_hash": _sha(b"ciphertext-bytes"),
        "encrypted_ipfs_cid": "bafyenc",
        "evidence_model_version": "1.0", "evidence_type": "encrypted_ipfs",
    }
    ev = _write_json(_TMP / "ev_enc.json", evidence)

    r = verify_encrypted_ipfs_standard(plain, cipher, ev)
    check("T19 valid encrypted evidence passes", r["status"] == "passed",
          str([c for c in r["checks"] if not c["passed"]]))
    checks = _checks_by_name(r)
    check("T20 plaintext hash checked", checks["file_hash_matches"]["passed"])
    check("T21 ciphertext hash checked",
          checks["encrypted_file_hash_matches"]["passed"])
    check("T22 encryption metadata presence checked",
          checks["encryption_metadata_present"]["passed"])
    check("T23 metadata check confirms the password is never stored",
          "never stored" in checks["encryption_metadata_present"]["details"])

    wrong_cipher = _TMP / "wrong.enc"
    wrong_cipher.write_bytes(b"not the ciphertext")
    r = verify_encrypted_ipfs_standard(plain, wrong_cipher, ev)
    check("T24 wrong ciphertext fails",
          not _checks_by_name(r)["encrypted_file_hash_matches"]["passed"])

    not_enc = {**evidence, "is_encrypted": False}
    ev_ne = _write_json(_TMP / "ev_not_enc.json", not_enc)
    r = verify_encrypted_ipfs_standard(plain, cipher, ev_ne)
    check("T25 non-encrypted record flagged",
          not _checks_by_name(r)["record_is_encrypted"]["passed"])


# ══════════════════════════════════════════════════════════════════
# 4. Merkle standard
# ══════════════════════════════════════════════════════════════════


def test_merkle_standard():
    section("Merkle Verification Standard")
    from proof_client.merkle_tree import get_merkle_root, generate_proof
    from proof_client.verification_standard import verify_merkle_standard

    files = []
    hashes = []
    for i in range(4):
        p = _TMP / f"leaf_{i}.txt"
        p.write_bytes(f"leaf content {i}".encode())
        files.append(p)
        hashes.append(_sha(f"leaf content {i}".encode()))

    root = get_merkle_root(hashes)
    steps = generate_proof(hashes, 2)
    proof = {
        "proof_type": "merkle_file_proof", "batch_id": "batch_t",
        "file_name": "leaf_2.txt", "file_hash": hashes[2],
        "merkle_root": root, "leaf_index": 2, "proof": steps,
        "network_key": "sepolia", "transaction_hash": _TX,
        "evidence_model_version": "1.0",
    }
    proof_path = _write_json(_TMP / "leaf2.proof.json", proof)

    batch = {
        "record_type": "merkle_batch", "batch_id": "batch_t",
        "merkle_root": root, "file_count": 4, "network_key": "sepolia",
        "transaction_hash": _TX, "evidence_model_version": "1.0",
    }
    batch_path = _write_json(_TMP / "batch_evidence.json", batch)

    r = verify_merkle_standard(files[2], proof_path, batch_path)
    check("T26 valid merkle proof passes", r["status"] == "passed",
          str([c for c in r["checks"] if not c["passed"]]))
    checks = _checks_by_name(r)
    check("T27 root recomputed", checks["merkle_root_recomputed"]["passed"])
    check("T28 batch root matched", checks["batch_root_matches"]["passed"])
    check("T29 on-chain reference reported",
          checks["onchain_reference_present"]["passed"])

    r = verify_merkle_standard(files[1], proof_path, batch_path)
    check("T30 wrong file fails hash check",
          r["status"] == "failed"
          and not _checks_by_name(r)["file_hash_matches"]["passed"])

    bad_batch = {**batch, "merkle_root": "0x" + "99" * 32}
    bad_batch_path = _write_json(_TMP / "bad_batch.json", bad_batch)
    r = verify_merkle_standard(files[2], proof_path, bad_batch_path)
    check("T31 mismatched batch root fails",
          not _checks_by_name(r)["batch_root_matches"]["passed"])

    tampered = dict(proof)
    tampered["proof"] = [{"position": "left", "hash": "0x" + "77" * 32}]
    tampered_path = _write_json(_TMP / "tampered.proof.json", tampered)
    r = verify_merkle_standard(files[2], tampered_path, batch_path)
    check("T32 tampered proof steps fail root recomputation",
          not _checks_by_name(r)["merkle_root_recomputed"]["passed"])

    r = verify_merkle_standard(files[2], proof_path)
    check("T33 batch evidence optional", r["status"] == "passed")


# ══════════════════════════════════════════════════════════════════
# 5. Deployment standard
# ══════════════════════════════════════════════════════════════════


def test_deployment_standard():
    section("Deployment Verification Standard")
    from proof_client.verification_standard import verify_deployment_standard

    dep = {
        "record_type": "contract_deployment",
        "contract_name": "ProofOfExistence", "network_key": "sepolia",
        "chain_id": 11155111, "contract_address": _ADDR,
        "deployer_address": _ADDR, "transaction_hash": _TX,
        "block_number": 42,
        "explorer_url": f"https://sepolia.etherscan.io/tx/{_TX}",
        "evidence_model_version": "1.0",
    }
    dep_path = _write_json(_TMP / "deployment_record.json", dep)

    r = verify_deployment_standard(dep_path)
    check("T34 valid deployment record passes", r["status"] == "passed",
          str([c for c in r["checks"] if not c["passed"]]))
    checks = _checks_by_name(r)
    check("T35 explorer URL cross-referenced",
          checks["explorer_url_references_tx"]["passed"])
    check("T36 deployment proof boundary excludes audits",
          any("audited" in s for s in r["what_is_not_proven"]))

    bad = {**dep, "explorer_url": "https://sepolia.etherscan.io/tx/0xother"}
    bad_path = _write_json(_TMP / "bad_dep.json", bad)
    r = verify_deployment_standard(bad_path)
    check("T37 explorer URL without tx hash fails",
          not _checks_by_name(r)["explorer_url_references_tx"]["passed"])

    invalid = {**dep, "contract_address": "0x123"}
    invalid_path = _write_json(_TMP / "invalid_dep.json", invalid)
    r = verify_deployment_standard(invalid_path)
    check("T38 schema-invalid record fails",
          not _checks_by_name(r)["schema_valid"]["passed"])


# ══════════════════════════════════════════════════════════════════
# 6. Package standard
# ══════════════════════════════════════════════════════════════════


def test_package_standard():
    section("Package Verification Standard")
    from proof_client.manifest import write_manifest
    from proof_client.verification_standard import verify_package_standard

    pkg = _TMP / "pkg"
    (pkg / "evidence").mkdir(parents=True)
    (pkg / "reports").mkdir()

    evidence = {
        "file_name": "work.txt", "file_hash": _sha(b"packaged work"),
        "uri": "poe://w", "tx_hash": "dd" * 32, "network_key": "sepolia",
        "evidence_model_version": "1.0",
    }
    (pkg / "evidence" / "evidence_1.json").write_text(
        json.dumps(evidence), encoding="utf-8"
    )
    (pkg / "reports" / "report.md").write_text("# report", encoding="utf-8")
    (pkg / "README.md").write_text("# package", encoding="utf-8")
    write_manifest(pkg)

    r = verify_package_standard(pkg)
    check("T39 intact package passes", r["status"] == "passed",
          str([c for c in r["checks"] if not c["passed"]]))
    checks = _checks_by_name(r)
    check("T40 manifest checksums verified",
          checks["manifest_checksums_match"]["passed"])
    check("T41 inner evidence validated",
          checks["evidence_valid:evidence_1.json"]["passed"])

    # Tamper with a file after the manifest was written.
    (pkg / "reports" / "report.md").write_text("# EDITED", encoding="utf-8")
    r = verify_package_standard(pkg)
    check("T42 tampered package fails",
          r["status"] == "failed"
          and not _checks_by_name(r)["manifest_checksums_match"]["passed"])

    r = verify_package_standard(_TMP / "no_such_pkg")
    check("T43 missing package fails cleanly", r["status"] == "failed")

    # Exported real package (Stage 6 pipeline) also passes the standard.
    from proof_client.evidence_schema import EvidenceRecord
    from proof_client.evidence_store import save_evidence
    from proof_client.package_exporter import build_package

    out = _TMP / "exported"
    out.mkdir()
    record = EvidenceRecord(
        file_name="stage14_pkg_test.txt",
        file_hash=_sha(b"stage14 package test"),
        uri="poe://stage14", tx_hash="ab" * 32, block_number=1,
        network_key="sepolia",
    )
    save_evidence(record)
    pkg_dir = build_package(record, out)
    r = verify_package_standard(pkg_dir)
    check("T44 exported package passes the standard",
          r["status"] == "passed",
          str([c for c in r["checks"] if not c["passed"]]))
    check("T45 exported package contains proof boundary notice",
          (pkg_dir / "verification" / "proof_boundary_notice.md").exists())
    check("T46 exported package contains standard summary",
          (pkg_dir / "verification" /
           "verification_standard_summary.md").exists())
    notice = (pkg_dir / "verification" /
              "proof_boundary_notice.md").read_text(encoding="utf-8")
    check("T47 notice states what is not proven",
          "does not prove" in notice)
    manifest = json.loads((pkg_dir / "manifest.json").read_text(encoding="utf-8"))
    check("T48 manifest carries evidence model version",
          manifest.get("evidence_model_version") == "1.0")


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("=" * 60)
    print("  Stage 14 Test Suite — Verification Standard")
    print("=" * 60)

    test_single_file_standard()
    test_ipfs_standard()
    test_encrypted_ipfs_standard()
    test_merkle_standard()
    test_deployment_standard()
    test_package_standard()

    total = _passed + _failed
    print(f"\n{'=' * 60}")
    print(f"  Stage 14 Verification Standard Results: {_passed}/{total} "
          f"passed, {_failed} failed")
    print(f"{'=' * 60}\n")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
