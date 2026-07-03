# Stage 14 — Evidence Model Documentation and Verification Standard

**Version:** v0.14.0
**Theme:** from engineering implementation to evidence standardisation.

Stages 12–13 made the system multi-network and cost-aware. Stage 14 does
not add pipeline features; it freezes and documents **what the system's
evidence actually is**: Evidence Model v1.0, Evidence Schema v1.0,
Verification Standard v1.0, an Evidence Package Standard, a Threat Model,
a Trust Boundary, and the tooling (validator + explainer) that makes the
standards executable.

## 1. Goals

- Answer: *what is a valid blockchain proof-of-existence evidence
  record?*
- Define every evidence type, every field, and every verification
  procedure.
- Make the **proof boundary explicit** — what each record proves and,
  just as importantly, what it does not prove.
- Keep every pre-Stage-14 record working (legacy compatibility).

Non-goals: new contract features, new deployments, new cryptography, UI
rewrites, auth — this is an architecture-and-documentation stage.

## 2. The standards (docs/)

| Document | Content |
|---|---|
| `evidence_model_v1.md` | The eight evidence types, their relationships, proof boundaries, versioning rules |
| `evidence_schema_v1.md` | Field-level schema: type, required, description, verification role, privacy risk |
| `verification_standard_v1.md` | Per-type third-party verification procedures (inputs, steps, failure cases, proven / not proven) |
| `evidence_package_standard_v1.md` | Package layout, manifest rules, required standards content |
| `threat_model_v1.md` | Threats mitigated vs explicitly not mitigated |
| `trust_boundary_v1.md` | Trusted / semi-trusted / untrusted classification |

## 3. Evidence Model v1.0 in one screen

Eight semantic types: `single_file`, `ipfs`, `encrypted_ipfs`,
`merkle_batch`, `merkle_proof`, `deployment`, `gas_study`,
`evidence_package`. Every new record carries:

```json
{
  "evidence_model_version": "1.0",
  "schema_version": "1.0",
  "verification_standard_version": "1.0",
  "evidence_type": "single_file"
}
```

Records without `evidence_model_version` are **legacy pre-v1.0**: still
valid, flagged with a warning, never rejected.

The Proof Boundary Notice, now printed on every certificate:

> This evidence proves that the recorded cryptographic hash was
> registered on the specified blockchain network at or before the
> recorded block timestamp. It does not by itself prove copyright
> ownership, legal authorship, originality, or absence of infringement.

## 4. New modules

### proof_client/evidence_model.py

Single source of truth: version constants, the evidence-type registry,
per-type proof boundaries, the Proof Boundary Notice,
`classify_evidence()` (explicit type → structural markers → storage
flags), `is_legacy()`, and `model_summary()` for the API.

### proof_client/evidence_validator.py + validate_evidence CLI

Evidence Schema v1.0 validation for all six record shapes, with
`validate_any()` auto-dispatch:

```bash
python -m proof_client.validate_evidence evidence.json
python -m proof_client.validate_evidence batch_evidence.json gas_study.json
python -m proof_client.validate_evidence --json evidence.json
```

Checks: required fields, types, `0x`-hex hash / address / tx formats,
positive `chain_id`, non-negative gas values, `file_count ≥ 1`, Merkle
step structure, manifest entries, ciphertext hash when `is_encrypted`,
explorer/network consistency (warning), `network_key` presence (warning),
legacy handling (warning). Exit codes: 0 valid / 1 invalid / 2 usage.

### proof_client/verification_standard.py

The Verification Standard as code. Six offline verifiers
(`verify_single_file_standard`, `verify_ipfs_standard`,
`verify_encrypted_ipfs_standard`, `verify_merkle_standard`,
`verify_deployment_standard`, `verify_package_standard`) each return:

```json
{
  "standard": "Verification Standard v1.0",
  "status": "passed",
  "checks": [{"name": "file_hash_matches", "passed": true, "details": "…"}],
  "what_is_proven": ["…"],
  "what_is_not_proven": ["…"]
}
```

`what_is_proven` is emptied whenever any check fails.

### proof_client/evidence_explainer.py + explain_evidence CLI

Translates any evidence JSON into plain language — summary, key facts,
proves / does-not-prove lists, verification hint:

```bash
python -m proof_client.explain_evidence evidence.json
```

## 5. Schema and storage changes

- `EvidenceRecord`, `BatchEvidence`, `DeploymentRecord`, `GasStudyRecord`
  gained the three version fields plus `evidence_type`.
  `EvidenceRecord.evidence_type` derives from storage flags at
  serialisation time (`encrypted_ipfs` → `ipfs` → `single_file`).
- Merkle proof JSONs and `manifest.json` now embed the version fields.
- SQLite migrations (idempotent `ensure_column`) add
  `evidence_model_version`, `schema_version`,
  `verification_standard_version`, `evidence_type` to the `evidence`,
  `batch_evidence_records`, and `deployment_records` tables.
- `record_type` is retained as the storage-level type;
  `evidence_type` is the semantic type.

## 6. Certificates, reports, packages

- Markdown + PDF certificates: new "Proof Boundary Notice" section and
  Evidence Model / Schema / Verification Standard / Evidence Type rows.
- Gas reports: new "Proof Boundary" section (measured receipts ≠ future
  costs).
- Evidence packages: `verification/proof_boundary_notice.md` and
  `verification/verification_standard_summary.md` are now always
  included.

## 7. API and dashboard

New endpoints (`api/routes_evidence_model.py`):

```
GET  /evidence-model                        → model summary
GET  /evidence-model/schema                 → field-level schema
GET  /evidence-model/verification-standard  → procedures
GET  /evidence-model/proof-boundaries       → per-type boundaries
POST /evidence-model/validate               → validate a JSON body
POST /evidence-model/explain                → explain a JSON body
GET  /evidence-model/explain/{file_hash}    → explain a stored record
```

Dashboard: `/dashboard/evidence-model` (types, boundaries, system
proves/does-not-prove), `/dashboard/verification-standard` (procedures),
`/dashboard/evidence/{hash}/explain` (per-record explanation), plus
"Explain Evidence" / "Proof Boundary" buttons on the evidence detail page
and a "Model" navbar entry.

## 8. Tests

| Suite | Tests |
|---|---|
| `proof_client.test_stage14_evidence_model` | 87 |
| `proof_client.test_stage14_evidence_validator` | 84 |
| `proof_client.test_stage14_verification_standard` | 48 |
| `api.test_stage14_evidence_model_api` | 46 |
| `api.test_stage14_dashboard` | 30 |
| **Stage 14 total** | **295** |

All previous suites (Stages 1–13, 1063 tests) still pass:
**1358 tests total**.

```bash
cd python-client
PYTHONPATH=. .venv/bin/python -m proof_client.test_stage14_evidence_model
PYTHONPATH=. .venv/bin/python -m proof_client.test_stage14_evidence_validator
PYTHONPATH=. .venv/bin/python -m proof_client.test_stage14_verification_standard
PYTHONPATH=. .venv/bin/python -m api.test_stage14_evidence_model_api
PYTHONPATH=. .venv/bin/python -m api.test_stage14_dashboard
```

## 9. Summary

Stage 13 answered *what it costs* to put a proof on-chain. Stage 14
answers *what that proof means*:

> The evidence hash proves the file. The network context tells where the
> proof lives. The gas record tells what it cost to put it there. The
> evidence model explains what that proof means.
