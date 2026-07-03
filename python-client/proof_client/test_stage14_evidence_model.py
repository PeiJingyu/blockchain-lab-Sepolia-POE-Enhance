"""
test_stage14_evidence_model.py — Stage 14 test suite (evidence model core)

Tests:
  1. Version constants and version_fields()
  2. Evidence type registry and proof boundaries
  3. classify_evidence() across all record shapes
  4. Version fields on EvidenceRecord / BatchEvidence / DeploymentRecord /
     GasStudyRecord
  5. SQLite Stage 14 column migrations
  6. Evidence explainer output
  7. Certificate / report proof boundary integration

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m proof_client.test_stage14_evidence_model
"""

import sqlite3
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
    print(f"  📐 {title}")
    print(f"{'━'*60}")


_HASH = "0x" + "ab" * 32
_HASH2 = "0x" + "cd" * 32
_ADDR = "0x" + "12" * 20


# ══════════════════════════════════════════════════════════════════
# 1. Version constants
# ══════════════════════════════════════════════════════════════════


def test_version_constants():
    section("Version Constants")
    from proof_client.evidence_model import (
        EVIDENCE_MODEL_VERSION,
        SCHEMA_VERSION,
        VERIFICATION_STANDARD_VERSION,
        VERIFICATION_STANDARD_NAME,
        version_fields,
    )

    check("T01 evidence model version is 1.0", EVIDENCE_MODEL_VERSION == "1.0")
    check("T02 schema version is 1.0", SCHEMA_VERSION == "1.0")
    check("T03 verification standard version is 1.0",
          VERIFICATION_STANDARD_VERSION == "1.0")
    check("T04 standard name embeds version",
          VERIFICATION_STANDARD_NAME == "Verification Standard v1.0")

    vf = version_fields()
    check("T05 version_fields has all three keys",
          set(vf) == {"evidence_model_version", "schema_version",
                      "verification_standard_version"})
    check("T06 version_fields values all 1.0",
          all(v == "1.0" for v in vf.values()))


# ══════════════════════════════════════════════════════════════════
# 2. Evidence types + proof boundaries
# ══════════════════════════════════════════════════════════════════


def test_evidence_types_and_boundaries():
    section("Evidence Types and Proof Boundaries")
    from proof_client.evidence_model import (
        EVIDENCE_TYPES,
        EVIDENCE_TYPE_TITLES,
        PROOF_BOUNDARIES,
        PROOF_BOUNDARY_NOTICE,
        SYSTEM_PROVES,
        SYSTEM_DOES_NOT_PROVE,
        proof_boundary,
        model_summary,
    )

    expected = {"single_file", "ipfs", "encrypted_ipfs", "merkle_batch",
                "merkle_proof", "deployment", "gas_study", "evidence_package"}
    check("T07 eight evidence types", set(EVIDENCE_TYPES) == expected)
    check("T08 every type has a title",
          set(EVIDENCE_TYPE_TITLES) == set(EVIDENCE_TYPES))
    check("T09 every type has a proof boundary",
          set(PROOF_BOUNDARIES) == set(EVIDENCE_TYPES))
    check("T10 every boundary has proves + does_not_prove",
          all({"proves", "does_not_prove"} <= set(b)
              for b in PROOF_BOUNDARIES.values()))
    check("T11 every boundary lists at least one claim each way",
          all(b["proves"] and b["does_not_prove"]
              for b in PROOF_BOUNDARIES.values()))

    check("T12 notice avoids over-claiming",
          "does not by itself prove copyright" in PROOF_BOUNDARY_NOTICE)
    check("T13 system proves list non-empty", len(SYSTEM_PROVES) >= 5)
    check("T14 system does-not-prove includes copyright",
          any("copyright" in s for s in SYSTEM_DOES_NOT_PROVE))

    pb = proof_boundary("single_file")
    check("T15 proof_boundary returns dict with proves", bool(pb["proves"]))
    pb_unknown = proof_boundary("nope")
    check("T16 unknown type falls back to system does-not-prove",
          pb_unknown["proves"] == [] and pb_unknown["does_not_prove"])

    summary = model_summary()
    check("T17 model_summary includes versions + types",
          summary["evidence_model_version"] == "1.0"
          and len(summary["supported_evidence_types"]) == 8)
    check("T18 model_summary includes proof boundary notice",
          summary["proof_boundary_notice"] == PROOF_BOUNDARY_NOTICE)


# ══════════════════════════════════════════════════════════════════
# 3. classify_evidence
# ══════════════════════════════════════════════════════════════════


def test_classify_evidence():
    section("Evidence Classification")
    from proof_client.evidence_model import classify_evidence, is_legacy

    check("T19 plain record → single_file",
          classify_evidence({"file_name": "a", "file_hash": _HASH,
                             "uri": "u"}) == "single_file")
    check("T20 record with CID → ipfs",
          classify_evidence({"file_name": "a", "file_hash": _HASH, "uri": "u",
                             "ipfs_cid": "bafy1"}) == "ipfs")
    check("T21 encrypted record → encrypted_ipfs",
          classify_evidence({"file_name": "a", "file_hash": _HASH, "uri": "u",
                             "is_encrypted": True,
                             "encrypted_ipfs_cid": "bafy2"}) == "encrypted_ipfs")
    check("T22 record_type merkle_batch → merkle_batch",
          classify_evidence({"record_type": "merkle_batch"}) == "merkle_batch")
    check("T23 record_type contract_deployment → deployment",
          classify_evidence({"record_type": "contract_deployment"}) == "deployment")
    check("T24 proof_type merkle_file_proof → merkle_proof",
          classify_evidence({"proof_type": "merkle_file_proof"}) == "merkle_proof")
    check("T25 package manifest → evidence_package",
          classify_evidence(
              {"package_type": "ProofOfExistenceEvidencePackage"}
          ) == "evidence_package")
    check("T26 study dict → gas_study",
          classify_evidence({"study_id": "g1", "records": []}) == "gas_study")
    check("T27 study record → gas_study",
          classify_evidence({"study_id": "g1", "workflow": "single_file"})
          == "gas_study")
    check("T28 explicit evidence_type wins",
          classify_evidence({"evidence_type": "ipfs", "file_hash": _HASH,
                             "file_name": "a"}) == "ipfs")
    check("T29 invalid explicit type falls back to structure",
          classify_evidence({"evidence_type": "banana", "file_name": "a",
                             "file_hash": _HASH}) == "single_file")
    check("T30 unknown dict → empty string", classify_evidence({"x": 1}) == "")
    check("T31 non-dict → empty string", classify_evidence("hello") == "")

    check("T32 is_legacy true without version field",
          is_legacy({"file_hash": _HASH}))
    check("T33 is_legacy false with version field",
          not is_legacy({"evidence_model_version": "1.0"}))


# ══════════════════════════════════════════════════════════════════
# 4. Version fields on the dataclasses
# ══════════════════════════════════════════════════════════════════


def test_dataclass_version_fields():
    section("Dataclass Version Fields")
    from proof_client.evidence_schema import EvidenceRecord
    from proof_client.merkle_evidence import BatchEvidence
    from proof_client.deployment_record import DeploymentRecord
    from proof_client.gas_study import GasStudyRecord

    r = EvidenceRecord(file_name="a.txt", file_hash=_HASH, uri="poe://a")
    d = r.to_dict()
    check("T34 EvidenceRecord has evidence_model_version",
          d["evidence_model_version"] == "1.0")
    check("T35 EvidenceRecord has schema_version", d["schema_version"] == "1.0")
    check("T36 EvidenceRecord has verification_standard_version",
          d["verification_standard_version"] == "1.0")
    check("T37 plain record serialises evidence_type single_file",
          d["evidence_type"] == "single_file")

    r_ipfs = EvidenceRecord(file_name="a", file_hash=_HASH, uri="u",
                            ipfs_cid="bafy1")
    check("T38 ipfs record serialises evidence_type ipfs",
          r_ipfs.to_dict()["evidence_type"] == "ipfs")

    r_enc = EvidenceRecord(file_name="a", file_hash=_HASH, uri="u",
                           is_encrypted=True, encrypted_ipfs_cid="bafy2")
    check("T39 encrypted record serialises evidence_type encrypted_ipfs",
          r_enc.to_dict()["evidence_type"] == "encrypted_ipfs")
    check("T40 semantic_evidence_type property matches",
          r_enc.semantic_evidence_type == "encrypted_ipfs")

    # evidence_type set late (after IPFS upload) still resolves at to_dict.
    r2 = EvidenceRecord(file_name="a", file_hash=_HASH, uri="u")
    r2.ipfs_cid = "bafy3"
    check("T41 evidence_type derived at serialisation time",
          r2.to_dict()["evidence_type"] == "ipfs")

    # Explicit value survives round-trip.
    d42 = r_enc.to_dict()
    back = EvidenceRecord.from_dict(d42)
    check("T42 evidence_type survives from_dict round-trip",
          back.evidence_type == "encrypted_ipfs")

    # Legacy dict without version fields still loads with defaults.
    legacy = EvidenceRecord.from_dict(
        {"file_name": "old", "file_hash": _HASH, "uri": "u"}
    )
    check("T43 legacy dict loads with default versions",
          legacy.evidence_model_version == "1.0")

    b = BatchEvidence(batch_id="b1", merkle_root=_HASH, file_count=3)
    bd = b.to_dict()
    check("T44 BatchEvidence carries version fields",
          bd["evidence_model_version"] == "1.0"
          and bd["schema_version"] == "1.0")
    check("T45 BatchEvidence evidence_type merkle_batch",
          bd["evidence_type"] == "merkle_batch")
    check("T46 BatchEvidence keeps record_type", bd["record_type"] == "merkle_batch")

    dep = DeploymentRecord(network_key="sepolia", chain_id=11155111,
                           contract_address=_ADDR)
    dd = dep.to_dict()
    check("T47 DeploymentRecord carries version fields",
          dd["evidence_model_version"] == "1.0")
    check("T48 DeploymentRecord evidence_type deployment",
          dd["evidence_type"] == "deployment")
    dep2 = DeploymentRecord.from_dict({"network_key": "anvil", "chain_id": 1})
    check("T49 DeploymentRecord.from_dict defaults versions",
          dep2.schema_version == "1.0")

    g = GasStudyRecord(
        study_id="s1", workflow="single_file", network_key="sepolia",
        network_display_name="Sepolia", chain_id=11155111,
        contract_address=_ADDR, transaction_hash=_HASH2, block_number=1,
        gas_used=1, effective_gas_price_wei=1, total_fee_wei=1,
        total_fee_eth="0", native_token_symbol="ETH", file_count=1,
        cost_per_file_wei=1, cost_per_file_eth="0",
    )
    gd = g.to_dict()
    check("T50 GasStudyRecord carries version fields",
          gd["evidence_model_version"] == "1.0")
    check("T51 GasStudyRecord evidence_type gas_study",
          gd["evidence_type"] == "gas_study")


# ══════════════════════════════════════════════════════════════════
# 5. SQLite migrations
# ══════════════════════════════════════════════════════════════════


def test_sqlite_migrations():
    section("SQLite Stage 14 Migrations")
    import proof_client.evidence_repository as repo_mod
    from proof_client.evidence_schema import EvidenceRecord

    tmp = Path(tempfile.mkdtemp(prefix="stage14_db_"))
    db = tmp / "test.db"

    orig = repo_mod.DB_PATH
    repo_mod.DB_PATH = db
    try:
        r = EvidenceRecord(file_name="m.txt", file_hash=_HASH, uri="poe://m",
                           network_key="sepolia")
        repo_mod.insert(r)

        conn = sqlite3.connect(db)
        conn.row_factory = sqlite3.Row
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(evidence)")}
        check("T52 evidence table has evidence_model_version",
              "evidence_model_version" in cols)
        check("T53 evidence table has schema_version", "schema_version" in cols)
        check("T54 evidence table has verification_standard_version",
              "verification_standard_version" in cols)
        check("T55 evidence table has evidence_type", "evidence_type" in cols)

        row = conn.execute("SELECT * FROM evidence").fetchone()
        check("T56 inserted row stores model version 1.0",
              row["evidence_model_version"] == "1.0")
        check("T57 inserted row stores evidence_type",
              row["evidence_type"] == "single_file")
        conn.close()

        loaded = repo_mod.find_by_hash(_HASH)
        check("T58 loaded record keeps evidence_type",
              loaded is not None and loaded.evidence_type == "single_file")

        # Batch table migration.
        from proof_client.merkle_evidence import BatchEvidence

        b = BatchEvidence(batch_id="b14", merkle_root=_HASH2, file_count=2,
                          transaction_hash="0x" + "ee" * 32)
        repo_mod.insert_batch_evidence(b.to_dict(), db_path=db)
        saved = repo_mod.find_batch_by_id("b14", db_path=db)
        check("T59 batch row stores model version",
              saved["evidence_model_version"] == "1.0")
        check("T60 batch row stores evidence_type merkle_batch",
              saved["evidence_type"] == "merkle_batch")

        # Legacy DB: simulate a pre-Stage-14 evidence table, then migrate.
        legacy_db = tmp / "legacy.db"
        conn = sqlite3.connect(legacy_db)
        conn.execute("CREATE TABLE evidence (id INTEGER PRIMARY KEY, "
                     "file_name TEXT, file_hash TEXT, uri TEXT, "
                     "created_at TEXT NOT NULL)")
        conn.execute("INSERT INTO evidence "
                     "(file_name, file_hash, uri, created_at) "
                     "VALUES ('old', ?, 'u', 'now')", (_HASH2,))
        conn.commit()
        conn.close()

        repo_mod.DB_PATH = legacy_db
        found = repo_mod.find_by_hash(_HASH2)
        check("T61 legacy row loads after migration", found is not None)
        check("T62 legacy row defaults to model version 1.0 column default",
              found.evidence_model_version == "1.0")
    finally:
        repo_mod.DB_PATH = orig

    # Deployment table migration.
    from proof_client.deployment_record import DeploymentRecord
    from proof_client.deployment_repository import (
        save_deployment_record,
        get_latest_deployment,
    )

    dep_db = tmp / "dep.db"
    dep = DeploymentRecord(network_key="sepolia", chain_id=11155111,
                           contract_address=_ADDR)
    save_deployment_record(dep, db_path=dep_db)
    latest = get_latest_deployment("sepolia", db_path=dep_db)
    check("T63 deployment row stores version fields",
          latest is not None and latest.evidence_model_version == "1.0")
    check("T64 deployment row stores evidence_type",
          latest.evidence_type == "deployment")


# ══════════════════════════════════════════════════════════════════
# 6. Evidence explainer
# ══════════════════════════════════════════════════════════════════


def test_evidence_explainer():
    section("Evidence Explainer")
    from proof_client.evidence_explainer import explain_evidence, render_text

    record = {
        "file_name": "novel.txt", "file_hash": _HASH, "uri": "poe://novel",
        "tx_hash": "ff" * 32, "block_number": 123456,
        "network": "Ethereum Sepolia", "chain_id": 11155111,
        "contract_address": _ADDR, "evidence_model_version": "1.0",
    }
    e = explain_evidence(record)
    check("T65 explainer classifies single_file", e["evidence_type"] == "single_file")
    check("T66 explainer has title", e["title"] == "Single-file Evidence")
    check("T67 explainer includes proves list", len(e["proves"]) >= 2)
    check("T68 explainer includes does-not-prove list",
          len(e["does_not_prove"]) >= 2)
    check("T69 explainer facts mention block",
          any("123456" in f for f in e["facts"]))
    check("T70 explanation text includes 'does not prove'",
          "does not prove" in e["explanation_text"])
    check("T71 explanation text includes verification hint",
          "How to verify" in e["explanation_text"])

    legacy = {"file_name": "old.txt", "file_hash": _HASH, "uri": "u"}
    el = explain_evidence(legacy)
    check("T72 legacy evidence labelled as legacy",
          any("legacy" in f for f in el["facts"]))

    batch = {"record_type": "merkle_batch", "batch_id": "b1",
             "file_count": 10, "merkle_root": _HASH,
             "transaction_hash": "0x" + "aa" * 32,
             "network": "Base Sepolia", "chain_id": 84532,
             "evidence_model_version": "1.0"}
    eb = explain_evidence(batch)
    check("T73 batch explanation mentions Merkle root registration",
          eb["evidence_type"] == "merkle_batch"
          and any("Merkle root" in p for p in eb["proves"]))

    dep = {"record_type": "contract_deployment", "contract_name": "ProofOfExistence",
           "contract_address": _ADDR, "network_display_name": "Sepolia",
           "chain_id": 11155111, "transaction_hash": "0x" + "bb" * 32,
           "evidence_model_version": "1.0"}
    ed = explain_evidence(dep)
    check("T74 deployment explanation warns about audit",
          any("audited" in s for s in ed["does_not_prove"]))

    gas = {"study_id": "g1", "records": [], "workflows": ["single_file"],
           "network_display_name": "Sepolia", "chain_id": 11155111,
           "evidence_model_version": "1.0"}
    eg = explain_evidence(gas)
    check("T75 gas study explanation warns about future costs",
          any("future" in s.lower() for s in eg["does_not_prove"]))

    unknown = explain_evidence({"mystery": True})
    check("T76 unknown object handled gracefully",
          unknown["evidence_type"] == "" and "Unrecognised" in unknown["title"])

    text = render_text(e)
    check("T77 render_text lists numbered claims", "  1." in text)


# ══════════════════════════════════════════════════════════════════
# 7. Certificates and reports
# ══════════════════════════════════════════════════════════════════


def test_certificate_integration():
    section("Certificate / Report Integration")
    from proof_client.evidence_schema import EvidenceRecord
    from proof_client.report_template import (
        build_certificate_data,
        build_markdown_certificate,
    )
    from proof_client.evidence_model import PROOF_BOUNDARY_NOTICE

    r = EvidenceRecord(file_name="w.txt", file_hash=_HASH, uri="poe://w",
                       tx_hash="cc" * 32, block_number=7)
    d = build_certificate_data(r)
    check("T78 certificate data has evidence model version",
          d["evidence_model_version"] == "1.0")
    check("T79 certificate data has evidence type",
          d["evidence_type"] == "single_file")
    check("T80 certificate data has proof boundary notice",
          d["proof_boundary_notice"] == PROOF_BOUNDARY_NOTICE)

    md = build_markdown_certificate(r)
    check("T81 markdown certificate has Proof Boundary Notice section",
          "## 9. Proof Boundary Notice" in md)
    check("T82 markdown certificate includes the notice text",
          "does not by itself prove copyright" in md)
    check("T83 markdown certificate shows evidence model version",
          "**Evidence Model Version** | 1.0" in md)
    check("T84 markdown certificate renumbers Limitations",
          "## 10. Limitations" in md)
    check("T85 markdown certificate renumbers Declaration",
          "## 11. Declaration" in md)

    # Gas report proof boundary.
    from proof_client.gas_report import build_markdown_report

    study = {
        "study_id": "g_test", "network_display_name": "Sepolia",
        "network_key": "sepolia", "chain_id": 11155111,
        "contract_address": _ADDR, "native_token_symbol": "ETH",
        "batch_size": 2, "workflows": ["single_file"],
        "created_at_utc": "2026-01-01T00:00:00+00:00", "records": [],
    }
    gmd = build_markdown_report(study)
    check("T86 gas report has Proof Boundary section",
          "## 9. Proof Boundary" in gmd)
    check("T87 gas report disclaims future costs",
          "do not guarantee future costs" in gmd)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("=" * 60)
    print("  Stage 14 Test Suite — Evidence Model Core")
    print("=" * 60)

    test_version_constants()
    test_evidence_types_and_boundaries()
    test_classify_evidence()
    test_dataclass_version_fields()
    test_sqlite_migrations()
    test_evidence_explainer()
    test_certificate_integration()

    total = _passed + _failed
    print(f"\n{'=' * 60}")
    print(f"  Stage 14 Evidence Model Results: {_passed}/{total} passed, "
          f"{_failed} failed")
    print(f"{'=' * 60}\n")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
