# Examples

Example evidence artifacts produced by the Proof-of-Existence evidence system.
Every JSON file here is **example only**: transaction hashes, addresses, CIDs,
salts and nonces are mock values. No real private keys, passwords, RPC URLs or
sensitive files are included.

All example evidence validates against Evidence Schema v1.0:

```bash
cd python-client
PYTHONPATH=. .venv/bin/python -m proof_client.validate_evidence \
    ../examples/single_file/evidence.example.json \
    ../examples/merkle_batch/batch_evidence.example.json \
    ../examples/encrypted_ipfs/evidence.example.json \
    ../examples/deployment/deployment_record.example.json \
    ../examples/gas_study/gas_study.example.json
```

## Directory Guide

| Directory | Shows |
|-----------|-------|
| `single_file/` | A plain single-file proof-of-existence evidence record |
| `merkle_batch/` | A 3-file Merkle batch: batch evidence + per-file proofs |
| `encrypted_ipfs/` | Encrypted-then-uploaded IPFS evidence (privacy-preserving) |
| `deployment/` | A contract deployment record |
| `gas_study/` | A standardised gas cost study (JSON + CSV + Markdown) |

## What These Prove — and Don't

An evidence record proves that a specific hash was registered on a specific
blockchain at a specific time by a specific address. It does **not** prove
legal authorship, copyright ownership, originality, or absence of
infringement. See `docs/evidence_model_v1.md` and
`docs/verification_standard_v1.md`.

## Merkle Batch Note

The Merkle root, leaf hashes and proof paths in `merkle_batch/` are **real**
values computed from the files in `merkle_batch/files/` — you can re-derive
them. Only the on-chain fields (tx hash, block number, owner) are mock.
