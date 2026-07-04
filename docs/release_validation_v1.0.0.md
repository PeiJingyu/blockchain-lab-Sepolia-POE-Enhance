# Release Validation — v1.0.0

Real-chain end-to-end validation of the v1.0.0 candidate (post-v0.16.0,
pre-tag), executed 2026-07-04. Unlike the automated suites (which mock
the chain seam), every transaction below was broadcast to and mined by a
real Anvil node (chain id 31337).

## Environment

| Item | Value |
|------|-------|
| Chain | Anvil (local), chain id 31337 |
| Wallet | Anvil dev account 0 (`0xf39F…2266`, well-known public dev key) |
| IPFS | mock provider (local content store) |
| App | v0.16.0 → 1.0.0 candidate, Python 3.14 |

## Anvil Full Workflow

| Step | Result | On-chain evidence |
|------|--------|-------------------|
| Deploy ProofOfExistence | ✅ | tx `0xd21842ef…a27ffb`, block 1, contract `0x5FbDB2315678afecb367f032d93F642f64180aa3`, 348,474 gas |
| Register single file | ✅ | tx `0xe86cf9f8…bde2fd`, block 2, 92,588 gas |
| Verify single file | ✅ | owner/timestamp/URI returned and matched |
| Merkle batch (3 files) | ✅ | root `0xcaf30fce…eb3075`, tx block 3 (and re-run block 4 after fix, root `0x2e8aa5ec…` study batch block later) |
| Per-file Merkle proof `--chain` | ✅ | proof verified locally AND against on-chain root |
| Tampered file negative test | ✅ FAILS as required | hash mismatch + root mismatch reported |
| Encrypted IPFS register | ✅ | tx `0xa42e0dc2…97c0127`, block 5, 137,863 gas; only ciphertext uploaded |
| Encrypted verify round-trip | ✅ | ciphertext hash matched, decrypted hash matched original |
| Package export + verify | ✅ | `evidence_package_20260704_e118616f.zip` — all files match manifest |
| Gas study (`--confirm`) | ✅ | `reports/gas_studies/gas_study_20260704_030111` (JSON/CSV/MD/PDF) |

## Backup / Restore Round-Trip

- `poe-app backup`: 87 files archived; `.env` and key material excluded
  (verified by archive inspection).
- `poe-app restore --confirm`: 87 files restored, no errors.

## Schema Regression on Real Evidence

All four newly produced real records validate against Evidence Schema
v1.0 via `proof_client.validate_evidence`: single-file record,
encrypted-IPFS record, batch evidence, per-file Merkle proof.

## Dashboard Pass

The dashboard is covered by `api.test_stage16_dashboard_hardening`
(46 checks: every page 200, nav links resolve, local-only notice,
confirmation checkboxes, no secrets, no tracebacks), re-run as part of
the full suite for this release.

## Sepolia Real-Network Status

Real Sepolia registrations exist from earlier stages (public testnet,
contract `0x6fc5d03e0c83698ec5a477bd9ad14724aa11e6a1`; see
`docs/sepolia_evidence_package.md` and historical evidence records).
The Sepolia workflow was **not re-run** for v1.0.0 because this
environment has no `SEPOLIA_RPC_URL` configured. Known, accepted gap:
the Sepolia path shares the identical network-context code path
validated above on Anvil, with chain-id verification enforced before
any transaction.

## Issues Found and Resolutions

**Issue #1 — wrong explorer URL on explorer-less networks (fixed).**
Batch evidence and per-file proofs registered on Anvil carried a
`https://sepolia.etherscan.io/tx/…` explorer URL: both
`batch_merkle_register.py` and `merkle_evidence.write_proof_json()` fell
back to the legacy global Sepolia explorer template when the resolved
network had no explorer configured. Fix: when a network config is
resolved, an empty `explorer_base_url` now yields an **empty**
`explorer_url` — never another network's explorer. The legacy
no-network-config path is unchanged. Confirmed by re-running the batch
registration on Anvil (both fields now empty) and locked in by Stage 17
regression tests. Single-file registration was already correct.

No other issues found. No defect affecting data integrity or secret
handling was observed.

## Verdict

All executable release criteria pass (`docs/v1_release_criteria.md`).
One cosmetic-but-real evidence-field bug was found and fixed with
regression coverage. The candidate is fit to tag as v1.0.0.
