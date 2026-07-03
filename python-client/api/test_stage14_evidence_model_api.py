"""
test_stage14_evidence_model_api.py — Stage 14 API test suite
(evidence model endpoints)

Tests:
  1. GET  /evidence-model
  2. GET  /evidence-model/schema
  3. GET  /evidence-model/verification-standard
  4. GET  /evidence-model/proof-boundaries
  5. POST /evidence-model/validate
  6. POST /evidence-model/explain
  7. GET  /evidence-model/explain/{file_hash}

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m api.test_stage14_evidence_model_api
"""

import sys
import warnings
from unittest.mock import patch

warnings.filterwarnings("ignore")

from fastapi.testclient import TestClient  # noqa: E402
from api.main import app  # noqa: E402

client = TestClient(app)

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
    print(f"  🌐 {title}")
    print(f"{'━'*60}")


_HASH = "0x" + "ab" * 32
_ADDR = "0x" + "12" * 20


# ══════════════════════════════════════════════════════════════════
# 1. GET /evidence-model
# ══════════════════════════════════════════════════════════════════


def test_get_model():
    section("GET /evidence-model")
    r = client.get("/evidence-model")
    check("T01 returns 200", r.status_code == 200)
    body = r.json()
    check("T02 status ok", body["status"] == "ok")
    check("T03 evidence model version 1.0",
          body["evidence_model_version"] == "1.0")
    check("T04 schema version 1.0", body["schema_version"] == "1.0")
    check("T05 verification standard version 1.0",
          body["verification_standard_version"] == "1.0")
    check("T06 eight supported types",
          len(body["supported_evidence_types"]) == 8)
    check("T07 single_file among types",
          "single_file" in body["supported_evidence_types"])
    check("T08 proof boundary notice present",
          "does not by itself prove copyright"
          in body["proof_boundary_notice"])
    check("T09 system_proves listed", len(body["system_proves"]) >= 5)
    check("T10 system_does_not_prove listed",
          len(body["system_does_not_prove"]) >= 5)


# ══════════════════════════════════════════════════════════════════
# 2. GET /evidence-model/schema
# ══════════════════════════════════════════════════════════════════


def test_get_schema():
    section("GET /evidence-model/schema")
    r = client.get("/evidence-model/schema")
    check("T11 returns 200", r.status_code == 200)
    body = r.json()
    schemas = body["record_schemas"]
    check("T12 six record schemas", len(schemas) == 6)
    check("T13 evidence_record schema present", "evidence_record" in schemas)
    fields = {f["name"]: f for f in schemas["evidence_record"]}
    check("T14 file_hash is required", fields["file_hash"]["required"])
    check("T15 fields carry descriptions",
          all(f["description"] for f in schemas["evidence_record"]))
    check("T16 version fields documented on every schema",
          all(any(f["name"] == "evidence_model_version" for f in s)
              for s in schemas.values()))
    check("T17 batch schema requires merkle_root",
          any(f["name"] == "merkle_root" and f["required"]
              for f in schemas["batch_evidence"]))


# ══════════════════════════════════════════════════════════════════
# 3. GET /evidence-model/verification-standard
# ══════════════════════════════════════════════════════════════════


def test_get_verification_standard():
    section("GET /evidence-model/verification-standard")
    r = client.get("/evidence-model/verification-standard")
    check("T18 returns 200", r.status_code == 200)
    body = r.json()
    check("T19 version 1.0", body["verification_standard_version"] == "1.0")
    procs = body["procedures"]
    check("T20 seven procedures", len(procs) == 7)
    check("T21 every procedure has inputs/steps/tool",
          all({"inputs", "steps", "tool", "evidence_type"} <= set(p)
              for p in procs))
    types = {p["evidence_type"] for p in procs}
    check("T22 covers merkle_proof and deployment",
          {"merkle_proof", "deployment"} <= types)


# ══════════════════════════════════════════════════════════════════
# 4. GET /evidence-model/proof-boundaries
# ══════════════════════════════════════════════════════════════════


def test_get_proof_boundaries():
    section("GET /evidence-model/proof-boundaries")
    r = client.get("/evidence-model/proof-boundaries")
    check("T23 returns 200", r.status_code == 200)
    pb = r.json()["proof_boundaries"]
    check("T24 boundaries for all eight types", len(pb) == 8)
    check("T25 each type has proves + does_not_prove",
          all({"proves", "does_not_prove"} <= set(v) for v in pb.values()))


# ══════════════════════════════════════════════════════════════════
# 5. POST /evidence-model/validate
# ══════════════════════════════════════════════════════════════════


def test_post_validate():
    section("POST /evidence-model/validate")

    good = {
        "file_name": "a.txt", "file_hash": _HASH, "uri": "poe://a",
        "network_key": "sepolia", "evidence_model_version": "1.0",
    }
    r = client.post("/evidence-model/validate", json=good)
    check("T26 valid record returns 200", r.status_code == 200)
    v = r.json()["validation"]
    check("T27 validation status valid", v["status"] == "valid")
    check("T28 evidence type detected", v["evidence_type"] == "single_file")

    bad = {"file_name": "a", "file_hash": "nope", "uri": "u",
           "chain_id": "x"}
    r = client.post("/evidence-model/validate", json=bad)
    check("T29 invalid record still returns 200", r.status_code == 200)
    v = r.json()["validation"]
    check("T30 validation status invalid", v["status"] == "invalid")
    check("T31 errors listed", len(v["errors"]) >= 2)

    legacy = {"file_name": "old", "file_hash": _HASH, "uri": "u"}
    r = client.post("/evidence-model/validate", json=legacy)
    v = r.json()["validation"]
    check("T32 legacy record valid with warning",
          v["status"] == "valid"
          and any("legacy" in w for w in v["warnings"]))

    r = client.post("/evidence-model/validate", json={"mystery": 1})
    v = r.json()["validation"]
    check("T33 unclassifiable object invalid", v["status"] == "invalid")

    batch = {"record_type": "merkle_batch", "batch_id": "b",
             "merkle_root": _HASH, "file_count": 2,
             "network_key": "sepolia", "evidence_model_version": "1.0"}
    r = client.post("/evidence-model/validate", json=batch)
    check("T34 batch dispatched correctly",
          r.json()["validation"]["evidence_type"] == "merkle_batch")


# ══════════════════════════════════════════════════════════════════
# 6. POST /evidence-model/explain
# ══════════════════════════════════════════════════════════════════


def test_post_explain():
    section("POST /evidence-model/explain")

    record = {
        "file_name": "a.txt", "file_hash": _HASH, "uri": "poe://a",
        "tx_hash": "ee" * 32, "block_number": 9,
        "network": "Ethereum Sepolia", "chain_id": 11155111,
        "evidence_model_version": "1.0",
    }
    r = client.post("/evidence-model/explain", json=record)
    check("T35 returns 200", r.status_code == 200)
    e = r.json()["explanation"]
    check("T36 explanation has title", e["title"] == "Single-file Evidence")
    check("T37 explanation lists proves", len(e["proves"]) >= 2)
    check("T38 explanation lists does_not_prove",
          len(e["does_not_prove"]) >= 2)
    check("T39 explanation includes rendered text",
          "does not prove" in e["explanation_text"])

    r = client.post("/evidence-model/explain", json={"mystery": 1})
    check("T40 unclassifiable object returns 422", r.status_code == 422)
    check("T41 error uses standard envelope",
          r.json()["status"] == "error")

    dep = {"record_type": "contract_deployment", "contract_name": "P",
           "network_key": "sepolia", "chain_id": 11155111,
           "contract_address": _ADDR, "evidence_model_version": "1.0"}
    r = client.post("/evidence-model/explain", json=dep)
    check("T42 deployment explained",
          r.json()["explanation"]["evidence_type"] == "deployment")


# ══════════════════════════════════════════════════════════════════
# 7. GET /evidence-model/explain/{file_hash}
# ══════════════════════════════════════════════════════════════════


def test_get_explain_stored():
    section("GET /evidence-model/explain/{file_hash}")

    stored = {
        "file_name": "stored.txt", "file_hash": _HASH, "uri": "poe://s",
        "tx_hash": "aa" * 32, "network": "Ethereum Sepolia",
        "chain_id": 11155111, "evidence_model_version": "1.0",
        "evidence_type": "single_file",
    }
    with patch("api.services.get_evidence_by_hash", return_value=stored):
        r = client.get(f"/evidence-model/explain/{_HASH}")
        check("T43 stored record explained", r.status_code == 200)
        check("T44 explanation matches stored record",
              r.json()["explanation"]["evidence_type"] == "single_file")

    with patch("api.services.get_evidence_by_hash", return_value=None):
        r = client.get(f"/evidence-model/explain/{_HASH}")
        check("T45 unknown hash returns 404", r.status_code == 404)
        check("T46 404 uses standard envelope",
              r.json()["status"] == "error")


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("=" * 60)
    print("  Stage 14 API Test Suite — Evidence Model Endpoints")
    print("=" * 60)

    test_get_model()
    test_get_schema()
    test_get_verification_standard()
    test_get_proof_boundaries()
    test_post_validate()
    test_post_explain()
    test_get_explain_stored()

    total = _passed + _failed
    print(f"\n{'=' * 60}")
    print(f"  Stage 14 Evidence Model API Results: {_passed}/{total} passed, "
          f"{_failed} failed")
    print(f"{'=' * 60}\n")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
