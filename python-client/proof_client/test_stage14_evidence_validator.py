"""
test_stage14_evidence_validator.py — Stage 14 test suite (schema validator)

Tests:
  1. Format helpers (hash / address / tx hash)
  2. validate_evidence_record (valid, invalid, legacy)
  3. validate_batch_evidence
  4. validate_deployment_record
  5. validate_gas_study_record (single + full study)
  6. validate_merkle_proof
  7. validate_package_manifest
  8. validate_any dispatch
  9. validate_evidence CLI

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m proof_client.test_stage14_evidence_validator
"""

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
    print(f"  🧾 {title}")
    print(f"{'━'*60}")


_HASH = "0x" + "ab" * 32
_HASH2 = "0x" + "cd" * 32
_ADDR = "0x" + "12" * 20
_TX = "ee" * 32


def _valid_record(**over):
    d = {
        "file_name": "a.txt",
        "file_hash": _HASH,
        "uri": "poe://a",
        "tx_hash": _TX,
        "block_number": 100,
        "gas_used": 50000,
        "owner": _ADDR,
        "timestamp": 1700000000,
        "network_key": "sepolia",
        "chain_id": 11155111,
        "contract_address": _ADDR,
        "evidence_model_version": "1.0",
        "schema_version": "1.0",
        "verification_standard_version": "1.0",
        "evidence_type": "single_file",
    }
    d.update(over)
    return d


# ══════════════════════════════════════════════════════════════════
# 1. Format helpers
# ══════════════════════════════════════════════════════════════════


def test_format_helpers():
    section("Format Helpers")
    from proof_client.evidence_validator import (
        is_valid_address,
        is_valid_hash,
        is_valid_tx_hash,
    )

    check("T01 valid 0x hash accepted", is_valid_hash(_HASH))
    check("T02 bare hash rejected by is_valid_hash",
          not is_valid_hash("ab" * 32))
    check("T03 short hash rejected", not is_valid_hash("0x" + "ab" * 31))
    check("T04 non-hex hash rejected", not is_valid_hash("0x" + "zz" * 32))
    check("T05 non-string hash rejected", not is_valid_hash(12345))

    check("T06 valid address accepted", is_valid_address(_ADDR))
    check("T07 short address rejected", not is_valid_address("0x1234"))
    check("T08 hash rejected as address", not is_valid_address(_HASH))

    check("T09 bare tx hash accepted", is_valid_tx_hash(_TX))
    check("T10 0x tx hash accepted", is_valid_tx_hash("0x" + _TX))
    check("T11 short tx hash rejected", not is_valid_tx_hash("0xabc"))


# ══════════════════════════════════════════════════════════════════
# 2. Evidence record validation
# ══════════════════════════════════════════════════════════════════


def test_validate_evidence_record():
    section("EvidenceRecord Validation")
    from proof_client.evidence_validator import validate_evidence_record

    r = validate_evidence_record(_valid_record())
    check("T12 valid record passes", r["status"] == "valid", str(r["errors"]))
    check("T13 no errors on valid record", r["errors"] == [])
    check("T14 evidence_type detected", r["evidence_type"] == "single_file")
    check("T15 schema version reported", r["schema_version"] == "1.0")

    r = validate_evidence_record({})
    check("T16 empty dict invalid", r["status"] == "invalid")
    check("T17 missing file_hash reported",
          any("file_hash" in e for e in r["errors"]))
    check("T18 missing file_name reported",
          any("file_name" in e for e in r["errors"]))
    check("T19 missing uri reported", any("uri" in e for e in r["errors"]))

    r = validate_evidence_record(_valid_record(file_hash="nothex"))
    check("T20 bad file_hash format rejected",
          any("0x-prefixed 32-byte hex" in e for e in r["errors"]))

    r = validate_evidence_record(_valid_record(tx_hash="0x123"))
    check("T21 bad tx hash rejected",
          any("transaction hash" in e for e in r["errors"]))

    r = validate_evidence_record(_valid_record(owner="not-an-address"))
    check("T22 bad owner address rejected",
          any("owner" in e for e in r["errors"]))

    r = validate_evidence_record(_valid_record(chain_id="11155111"))
    check("T23 string chain_id rejected",
          any("chain_id must be an integer" in e for e in r["errors"]))

    r = validate_evidence_record(_valid_record(chain_id=True))
    check("T24 boolean chain_id rejected",
          any("chain_id must be an integer" in e for e in r["errors"]))

    r = validate_evidence_record(_valid_record(block_number=-1))
    check("T25 negative block_number rejected",
          any("block_number" in e for e in r["errors"]))

    r = validate_evidence_record(_valid_record(gas_used=-5))
    check("T26 negative gas_used rejected",
          any("gas_used" in e for e in r["errors"]))

    legacy = {"file_name": "old.txt", "file_hash": _HASH, "uri": "u"}
    r = validate_evidence_record(legacy)
    check("T27 legacy record still valid", r["status"] == "valid")
    check("T28 legacy warning emitted",
          any("legacy" in w for w in r["warnings"]))

    r = validate_evidence_record(_valid_record(network_key=""))
    check("T29 missing network_key warns, not errors",
          r["status"] == "valid"
          and any("network_key" in w for w in r["warnings"]))

    r = validate_evidence_record(_valid_record(
        explorer_base_url="https://sepolia.etherscan.io",
        explorer_tx_url="https://basescan.org/tx/",
    ))
    check("T30 cross-network explorer URL warns",
          any("different network" in w for w in r["warnings"]))

    r = validate_evidence_record(_valid_record(is_encrypted=True))
    check("T31 encrypted without ciphertext hash is an error",
          any("encrypted_file_hash" in e for e in r["errors"]))

    r = validate_evidence_record(_valid_record(
        is_encrypted=True, encrypted_file_hash="zz",
    ))
    check("T32 bad ciphertext hash format rejected",
          any("encrypted_file_hash" in e for e in r["errors"]))

    r = validate_evidence_record(_valid_record(
        is_encrypted=True, encrypted_file_hash=_HASH2,
        encrypted_ipfs_cid="bafyenc", evidence_type="encrypted_ipfs",
    ))
    check("T33 valid encrypted record passes and classifies",
          r["status"] == "valid" and r["evidence_type"] == "encrypted_ipfs")

    r = validate_evidence_record(_valid_record(schema_version="2.7"))
    check("T34 future schema version warns",
          any("differs from the current" in w for w in r["warnings"]))

    r = validate_evidence_record("not a dict")
    check("T35 non-dict rejected", r["status"] == "invalid")


# ══════════════════════════════════════════════════════════════════
# 3. Batch evidence validation
# ══════════════════════════════════════════════════════════════════


def test_validate_batch_evidence():
    section("BatchEvidence Validation")
    from proof_client.evidence_validator import validate_batch_evidence

    batch = {
        "record_type": "merkle_batch", "batch_id": "batch_1",
        "merkle_root": _HASH, "file_count": 4, "chain_id": 84532,
        "contract_address": _ADDR, "owner_address": _ADDR,
        "transaction_hash": "0x" + _TX, "network_key": "base_sepolia",
        "evidence_model_version": "1.0",
    }
    r = validate_batch_evidence(batch)
    check("T36 valid batch passes", r["status"] == "valid", str(r["errors"]))
    check("T37 batch evidence_type", r["evidence_type"] == "merkle_batch")

    r = validate_batch_evidence({})
    check("T38 empty batch invalid", r["status"] == "invalid")
    check("T39 missing merkle_root reported",
          any("merkle_root" in e for e in r["errors"]))
    check("T40 missing batch_id reported",
          any("batch_id" in e for e in r["errors"]))

    r = validate_batch_evidence({**batch, "merkle_root": "abc"})
    check("T41 bad merkle_root format rejected",
          any("merkle_root" in e for e in r["errors"]))

    r = validate_batch_evidence({**batch, "file_count": 0})
    check("T42 zero file_count rejected",
          any("file_count" in e for e in r["errors"]))

    r = validate_batch_evidence({**batch, "gas_used": -1})
    check("T43 negative gas rejected",
          any("gas_used" in e for e in r["errors"]))

    no_net = dict(batch)
    del no_net["network_key"]
    r = validate_batch_evidence(no_net)
    check("T44 missing network_key warns",
          any("network_key" in w for w in r["warnings"]))


# ══════════════════════════════════════════════════════════════════
# 4. Deployment record validation
# ══════════════════════════════════════════════════════════════════


def test_validate_deployment_record():
    section("DeploymentRecord Validation")
    from proof_client.evidence_validator import validate_deployment_record

    dep = {
        "record_type": "contract_deployment",
        "contract_name": "ProofOfExistence", "network_key": "sepolia",
        "chain_id": 11155111, "contract_address": _ADDR,
        "deployer_address": _ADDR, "transaction_hash": "0x" + _TX,
        "block_number": 5, "gas_used": 500000,
        "evidence_model_version": "1.0",
    }
    r = validate_deployment_record(dep)
    check("T45 valid deployment passes", r["status"] == "valid", str(r["errors"]))
    check("T46 deployment evidence_type", r["evidence_type"] == "deployment")

    r = validate_deployment_record({})
    check("T47 empty deployment invalid", r["status"] == "invalid")
    check("T48 missing contract_address reported",
          any("contract_address" in e for e in r["errors"]))

    r = validate_deployment_record({**dep, "contract_address": "0x123"})
    check("T49 bad contract address rejected",
          any("contract_address" in e for e in r["errors"]))

    r = validate_deployment_record({**dep, "chain_id": 0})
    check("T50 zero chain_id rejected",
          any("chain_id" in e for e in r["errors"]))

    r = validate_deployment_record({**dep, "deployment_fee_wei": -3})
    check("T51 negative fee rejected",
          any("deployment_fee_wei" in e for e in r["errors"]))


# ══════════════════════════════════════════════════════════════════
# 5. Gas study validation
# ══════════════════════════════════════════════════════════════════


def test_validate_gas_study():
    section("GasStudy Validation")
    from proof_client.evidence_validator import validate_gas_study_record

    rec = {
        "study_id": "gas_study_1", "workflow": "single_file",
        "network_key": "sepolia", "chain_id": 11155111,
        "transaction_hash": "0x" + _TX, "gas_used": 50000,
        "effective_gas_price_wei": 2, "total_fee_wei": 100000,
        "file_count": 1, "evidence_model_version": "1.0",
    }
    r = validate_gas_study_record(rec)
    check("T52 valid gas record passes", r["status"] == "valid", str(r["errors"]))
    check("T53 gas evidence_type", r["evidence_type"] == "gas_study")

    r = validate_gas_study_record({**rec, "gas_used": -1})
    check("T54 negative gas_used rejected",
          any("gas_used" in e for e in r["errors"]))

    r = validate_gas_study_record({**rec, "file_count": 0})
    check("T55 zero file_count rejected",
          any("file_count" in e for e in r["errors"]))

    study = {
        "study_id": "gas_study_2", "chain_id": 11155111,
        "records": [rec, {**rec, "workflow": "merkle_batch"}],
        "evidence_model_version": "1.0",
    }
    r = validate_gas_study_record(study)
    check("T56 full study with valid records passes", r["status"] == "valid")

    bad_study = {
        "study_id": "gas_study_3",
        "records": [{**rec, "gas_used": -9}],
    }
    r = validate_gas_study_record(bad_study)
    check("T57 inner record errors surface with index",
          any(e.startswith("records[0]") for e in r["errors"]))

    r = validate_gas_study_record({"study_id": "x", "records": "nope"})
    check("T58 non-list records rejected",
          any("records must be a list" in e for e in r["errors"]))


# ══════════════════════════════════════════════════════════════════
# 6. Merkle proof validation
# ══════════════════════════════════════════════════════════════════


def test_validate_merkle_proof():
    section("MerkleProof Validation")
    from proof_client.evidence_validator import validate_merkle_proof

    proof = {
        "proof_type": "merkle_file_proof", "file_hash": _HASH,
        "merkle_root": _HASH2, "leaf_index": 0,
        "proof": [{"position": "right", "hash": _HASH2}],
        "network_key": "sepolia", "transaction_hash": "0x" + _TX,
        "evidence_model_version": "1.0",
    }
    r = validate_merkle_proof(proof)
    check("T59 valid proof passes", r["status"] == "valid", str(r["errors"]))
    check("T60 proof evidence_type", r["evidence_type"] == "merkle_proof")

    r = validate_merkle_proof({**proof, "leaf_index": -1})
    check("T61 negative leaf_index rejected",
          any("leaf_index" in e for e in r["errors"]))

    r = validate_merkle_proof({**proof, "proof": [{"position": "up",
                                                   "hash": _HASH2}]})
    check("T62 bad step position rejected",
          any("position" in e for e in r["errors"]))

    r = validate_merkle_proof({**proof, "proof": [{"position": "left",
                                                   "hash": "xyz"}]})
    check("T63 bad step hash rejected",
          any("proof[0].hash" in e for e in r["errors"]))

    r = validate_merkle_proof({**proof, "proof": ["notdict"]})
    check("T64 non-object step rejected",
          any("must be an object" in e for e in r["errors"]))

    no_net = dict(proof)
    del no_net["network_key"]
    r = validate_merkle_proof(no_net)
    check("T65 missing network_key warns",
          any("network_key" in w for w in r["warnings"]))

    # Empty proof list is legal (single-leaf batch).
    r = validate_merkle_proof({**proof, "proof": []})
    check("T66 empty proof list accepted (single leaf)",
          r["status"] == "valid")


# ══════════════════════════════════════════════════════════════════
# 7. Package manifest validation
# ══════════════════════════════════════════════════════════════════


def test_validate_manifest():
    section("Package Manifest Validation")
    from proof_client.evidence_validator import validate_package_manifest

    manifest = {
        "package_version": "1.0",
        "package_type": "ProofOfExistenceEvidencePackage",
        "evidence_model_version": "1.0",
        "files": [
            {"path": "README.md", "sha256": "ab" * 32},
            {"path": "evidence/evidence_1.json", "sha256": "cd" * 32},
        ],
    }
    r = validate_package_manifest(manifest)
    check("T67 valid manifest passes", r["status"] == "valid", str(r["errors"]))
    check("T68 manifest evidence_type", r["evidence_type"] == "evidence_package")

    r = validate_package_manifest({**manifest, "package_type": "Other"})
    check("T69 wrong package_type rejected",
          any("package_type" in e for e in r["errors"]))

    r = validate_package_manifest({**manifest, "files": [{"sha256": "ab" * 32}]})
    check("T70 file entry without path rejected",
          any("path is missing" in e for e in r["errors"]))

    r = validate_package_manifest(
        {**manifest, "files": [{"path": "a", "sha256": "short"}]}
    )
    check("T71 bad sha256 rejected",
          any("sha256" in e for e in r["errors"]))

    r = validate_package_manifest({**manifest, "files": []})
    check("T72 empty file list warns",
          r["status"] == "valid" and any("no files" in w for w in r["warnings"]))


# ══════════════════════════════════════════════════════════════════
# 8. validate_any dispatch
# ══════════════════════════════════════════════════════════════════


def test_validate_any():
    section("validate_any Dispatch")
    from proof_client.evidence_validator import validate_any

    check("T73 dispatches evidence record",
          validate_any(_valid_record())["evidence_type"] == "single_file")
    check("T74 dispatches batch",
          validate_any({"record_type": "merkle_batch", "batch_id": "b",
                        "merkle_root": _HASH, "file_count": 1,
                        "network_key": "sepolia",
                        "evidence_model_version": "1.0"})["status"] == "valid")
    check("T75 dispatches deployment",
          validate_any({"record_type": "contract_deployment",
                        "contract_name": "P", "network_key": "sepolia",
                        "chain_id": 1, "contract_address": _ADDR,
                        "evidence_model_version": "1.0"})["status"] == "valid")
    check("T76 dispatches merkle proof",
          validate_any({"proof_type": "merkle_file_proof",
                        "file_hash": _HASH, "merkle_root": _HASH2,
                        "leaf_index": 0, "proof": [],
                        "network_key": "sepolia",
                        "evidence_model_version": "1.0"})["status"] == "valid")
    r = validate_any({"mystery": 1})
    check("T77 unclassifiable object invalid",
          r["status"] == "invalid"
          and any("unrecognised" in e.lower() for e in r["errors"]))
    check("T78 non-dict invalid", validate_any(42)["status"] == "invalid")


# ══════════════════════════════════════════════════════════════════
# 9. CLI
# ══════════════════════════════════════════════════════════════════


def test_cli():
    section("validate_evidence CLI")
    from proof_client.validate_evidence import main as cli_main

    tmp = Path(tempfile.mkdtemp(prefix="stage14_cli_"))

    good = tmp / "good.json"
    good.write_text(json.dumps(_valid_record()), encoding="utf-8")
    check("T79 CLI exit 0 on valid evidence", cli_main([str(good)]) == 0)

    bad = tmp / "bad.json"
    bad.write_text(json.dumps({"file_name": "x", "file_hash": "zzz",
                               "uri": "u"}), encoding="utf-8")
    check("T80 CLI exit 1 on invalid evidence", cli_main([str(bad)]) == 1)

    check("T81 CLI exit 2 on missing file",
          cli_main([str(tmp / "none.json")]) == 2)

    notjson = tmp / "notjson.json"
    notjson.write_text("{{{", encoding="utf-8")
    check("T82 CLI exit 2 on malformed JSON", cli_main([str(notjson)]) == 2)

    check("T83 CLI multiple files: any invalid → exit 1",
          cli_main([str(good), str(bad)]) == 1)
    check("T84 CLI --json mode works",
          cli_main(["--json", str(good)]) == 0)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("=" * 60)
    print("  Stage 14 Test Suite — Evidence Validator")
    print("=" * 60)

    test_format_helpers()
    test_validate_evidence_record()
    test_validate_batch_evidence()
    test_validate_deployment_record()
    test_validate_gas_study()
    test_validate_merkle_proof()
    test_validate_manifest()
    test_validate_any()
    test_cli()

    total = _passed + _failed
    print(f"\n{'=' * 60}")
    print(f"  Stage 14 Validator Results: {_passed}/{total} passed, "
          f"{_failed} failed")
    print(f"{'=' * 60}\n")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
