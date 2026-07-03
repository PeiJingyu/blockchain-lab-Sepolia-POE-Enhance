# Verification Standard v1.0

**Status:** Frozen (Stage 14)
**Programmatic form:** `proof_client/verification_standard.py`
**Companion:** [Evidence Model v1.0](evidence_model_v1.md) ·
[Evidence Schema v1.0](evidence_schema_v1.md)

This standard defines how an independent third party verifies each
evidence type. Every procedure separates:

- **offline checks** — deterministic; require only the evidence and the
  bytes (hashing, Merkle recomputation, manifest checksums)
- **on-chain checks** — require querying the referenced blockchain via an
  RPC node or block explorer; cross-check multiple sources if you do not
  trust a single provider

Each section lists Inputs, Steps, Expected result, Failure cases, What is
proven, and What is not proven.

---

## 1. Verify a single-file evidence record

**Inputs:** the original file; the evidence JSON.

**Steps:**
1. Validate the evidence JSON:
   `python -m proof_client.validate_evidence evidence.json`
2. Recompute the file hash: `shasum -a 256 <file>` — must equal
   `file_hash` (ignoring the `0x` prefix).
3. On-chain: call `verify(fileHash)` on `contract_address` for the
   recorded `chain_id`; the returned owner must equal `owner` and the
   record must exist. Tool: `python -m proof_client.verify_file <file>`.
4. Optionally fetch the transaction receipt for `tx_hash` and confirm
   `block_number` and the block timestamp.

**Expected result:** all steps pass; the offline standard reports
`status: passed` via
`verification_standard.verify_single_file_standard(file, evidence)`.

**Failure cases:** hash mismatch (file modified or wrong file); schema
invalid; no `tx_hash` (record never registered); on-chain lookup returns
no record or a different owner (wrong network, wrong contract, or false
evidence).

**Proven:** the exact bytes existed at or before the block timestamp on
that network. **Not proven:** authorship, originality, non-infringement.

## 2. Verify an IPFS evidence record

**Inputs:** the original file; the evidence JSON (with `ipfs_cid`).

**Steps:** run procedure 1, then:
1. Confirm `ipfs_uri == ipfs://<ipfs_cid>` and, if present,
   `ipfs_sha256 == file_hash`.
2. Download the CID from any IPFS gateway and recompute its SHA-256 — it
   must equal `file_hash`.
   Tool: `python -m proof_client.verify_ipfs --hash <file_hash>`.

**Failure cases:** CID unreachable (not proof of tampering — content may
simply be unpinned); downloaded content hashes differently (CID does not
correspond to the registered file).

**Proven:** the CID addresses the registered content. **Not proven:**
perpetual availability, pinning, copyright.

## 3. Verify an encrypted-IPFS evidence record

**Inputs:** the original file (if held); the ciphertext (local or fetched
from `encrypted_ipfs_cid`); the evidence JSON; the password (only for
full decryption — held by the owner, never part of the evidence).

**Steps:**
1. Validate the evidence JSON; `is_encrypted` must be true and
   `encrypted_file_hash` present.
2. Plaintext check: SHA-256 of the original must equal `file_hash`.
3. Ciphertext check: SHA-256 of the IPFS blob must equal
   `encrypted_file_hash`.
4. Full check (owner-assisted): decrypt with the password using the
   recorded public parameters (salt, nonce, KDF) and confirm the
   recovered plaintext hashes to `file_hash`.
   Tool: `python -m proof_client.verify_encrypted_ipfs --hash <file_hash>`.
5. On-chain: as in procedure 1 (the **plaintext** hash is what is
   registered).

Offline form (steps 1–3):
`verify_encrypted_ipfs_standard(original, ciphertext, evidence)`.

**Failure cases:** ciphertext hash mismatch (wrong or modified blob);
decryption failure (wrong password — GCM authentication fails); decrypted
content hash mismatch (ciphertext does not contain the registered file).

**Proven:** plaintext-hash registration; ciphertext integrity; that IPFS
holds ciphertext only. **Not proven:** password secrecy or strength;
that the plaintext was ever disclosed; copyright.

## 4. Verify a Merkle proof

**Inputs:** the member file; its proof JSON; optionally the batch
evidence JSON.

**Steps:**
1. Validate the proof JSON (leaf/root format, step structure).
2. Recompute the file's SHA-256; it must equal the proof's `file_hash`.
3. Fold the leaf up the proof steps
   (`SHA-256(left || right)`, positions as recorded); the result must
   equal `merkle_root`.
4. If batch evidence is supplied: its `merkle_root` must equal the
   proof's, and it must carry the registration `transaction_hash`.
5. On-chain: `verify(merkle_root)` must exist on the recorded network.
   Tool: `python -m proof_client.verify_merkle_proof --file <f> --proof
   <p> --chain`.

Offline form: `verify_merkle_standard(file, proof, batch_evidence)`.

**Failure cases:** leaf mismatch (wrong/modified file); recomputed root
mismatch (tampered proof steps or foreign proof); batch/proof root
mismatch (proof from a different batch); root not registered on-chain.

**Proven:** batch membership of this file under an on-chain root. **Not
proven:** anything about files without preserved proofs; batch-wide
copyright.

## 5. Verify a deployment record

**Inputs:** the deployment record JSON.

**Steps:**
1. Validate the record
   (`python -m proof_client.validate_evidence deployment_record.json`).
2. Fetch the receipt for `transaction_hash` on the recorded chain; the
   receipt's `contractAddress` must equal `contract_address` and the
   sender must equal `deployer_address`.
3. `eth_getCode(contract_address)` must return non-empty bytecode.
4. Cross-check `explorer_url` (it must reference the same transaction).

Offline form: `verify_deployment_standard(record_path)`.

**Failure cases:** no receipt (wrong network or fabricated record);
address mismatch; empty code (self-destructed or wrong address).

**Proven:** the contract exists at that address on that chain, deployed in
that transaction. **Not proven:** audit status, deployer trustworthiness,
absence of bugs.

## 6. Verify a gas study record

**Inputs:** `gas_study.json` (or a single record).

**Steps:**
1. Validate the study; every inner record is checked.
2. For each record, fetch the receipt for `transaction_hash` and confirm
   `gas_used` and `effective_gas_price_wei`; recompute
   `total_fee = gas_used × effective_gas_price_wei` and
   `cost_per_file = total_fee / file_count`.

**Failure cases:** receipt values differ from recorded values; missing
transactions.

**Proven:** measured historical cost. **Not proven:** any future or
cross-network cost.

## 7. Verify an evidence package

**Inputs:** the package ZIP or extracted directory.

**Steps:**
1. Checksum every file against `manifest.json`:
   `python -m proof_client.verify_package <package.zip>`.
2. Validate each `evidence/*.json` against the schema.
3. Run the matching per-type procedure above on the inner evidence.
4. Read `verification/proof_boundary_notice.md` for the applicable proof
   boundary.

Offline form: `verify_package_standard(package_dir)`.

**Failure cases:** any checksum mismatch (the package was modified after
manifest generation); missing manifest; invalid inner evidence.

**Proven:** package integrity plus whatever the inner records prove.
**Not proven:** anything beyond the inner records' proof boundaries.

---

## Report format

Every programmatic verifier returns:

```json
{
  "standard": "Verification Standard v1.0",
  "evidence_type": "single_file",
  "status": "passed",
  "checks": [
    {"name": "file_hash_matches", "passed": true,
     "details": "Computed SHA-256 equals evidence file_hash"}
  ],
  "what_is_proven": ["…"],
  "what_is_not_proven": ["…"]
}
```

`what_is_proven` is emptied when any check fails — a partially verified
record proves nothing yet; `what_is_not_proven` is always shown.
