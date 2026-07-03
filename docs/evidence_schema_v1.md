# Evidence Schema v1.0

**Status:** Frozen (Stage 14)
**Validator:** `python -m proof_client.validate_evidence <file.json>`
**Companion:** [Evidence Model v1.0](evidence_model_v1.md)

Field-level definition of every evidence object. Each table lists:
field name, type, required, description, example, verification role, and
privacy risk.

Format conventions:

- **hash** — `0x` + 64 lowercase hex chars (SHA-256 / Merkle root)
- **tx hash** — 64 hex chars, `0x` prefix optional (legacy records store
  it without the prefix)
- **address** — `0x` + 40 hex chars
- **timestamps** — Unix seconds (`timestamp`, `block_timestamp`) or
  ISO-8601 UTC strings (`created_at`, `*_utc`)

## 1. Common version fields (all record types)

| Field | Type | Required | Description |
|---|---|---|---|
| `evidence_model_version` | string | no¹ | Evidence Model version ("1.0"). Missing ⇒ legacy pre-v1.0 |
| `schema_version` | string | no¹ | Evidence Schema version ("1.0") |
| `verification_standard_version` | string | no¹ | Verification Standard version ("1.0") |
| `evidence_type` | string | no¹ | Semantic type: `single_file` \| `ipfs` \| `encrypted_ipfs` \| `merkle_batch` \| `merkle_proof` \| `deployment` \| `gas_study` \| `evidence_package` |

¹ Written by all Stage 14+ tooling; validators accept their absence with a
legacy warning.

## 2. EvidenceRecord (`single_file` / `ipfs` / `encrypted_ipfs`)

### Core fields

| Field | Type | Required | Description | Verification role | Privacy risk |
|---|---|---|---|---|---|
| `file_name` | string | yes | Original file name | context only | low — may reveal a work title |
| `file_hash` | hash | yes | SHA-256 of the original file; the PRIMARY evidence hash registered on-chain | recompute and compare | low, but known files are identifiable by hash |
| `uri` | string | yes | URI stored with the hash on-chain (`poe://…` or `ipfs://…`) | cross-check against on-chain record | low |
| `tx_hash` | tx hash | no² | Registration transaction | fetch receipt via RPC/explorer | none |
| `block_number` | int ≥ 0 | no | Block containing the registration | cross-check with receipt | none |
| `gas_used` | int ≥ 0 | no | Gas consumed by the registration | cross-check with receipt | none |
| `owner` | address | no | Registrant wallet address | must equal contract's stored owner | medium — links evidence to a wallet |
| `timestamp` | int ≥ 0 | no | Block timestamp (Unix) | the "existed at or before" instant | none |
| `status` | string | no | Human-readable tx status | informational | none |
| `note` | string/null | no | Free-form note | none | depends on content |
| `created_at` | ISO string | auto | Local record creation time | informational (NOT the proof time) | none |

² Required in practice for a verifiable record: without `tx_hash` the
verification standard reports `onchain_reference_present = failed`.

**Example:** `"file_hash": "0x2fea37374064397e716cdbb4e4f7893952155ac87de17ef300721252574c09d7"`

### Network fields (Stage 12/13)

| Field | Type | Required | Description | Verification role |
|---|---|---|---|---|
| `network` | string | no | Display name, e.g. "Ethereum Sepolia" | informational |
| `network_key` | string | recommended | Machine key, e.g. `sepolia`, `base_sepolia` — missing triggers a validator warning | selects RPC/chain to query |
| `chain_id` | int | no | EIP-155 chain ID | must match the queried chain |
| `contract_address` | address | no | ProofOfExistence contract | the contract to call `verify()` on |
| `explorer_tx_url` / `explorer_base_url` | string | no | Explorer link parts | human cross-check; base/tx mismatch triggers a warning |
| `effective_gas_price_wei`, `total_fee_wei` | int ≥ 0 | no | Actual cost fields | cross-check with receipt |
| `total_fee_eth`, `native_token_symbol` | string | no | Cost display fields | informational |

### IPFS fields (Stage 7)

| Field | Type | Required | Description | Verification role | Privacy risk |
|---|---|---|---|---|---|
| `ipfs_cid` | string | for `ipfs` | Content identifier | fetch and re-hash content | **high for sensitive files: content is public** |
| `ipfs_uri` | string | no | `ipfs://<cid>` | must equal CID | as above |
| `ipfs_gateway_url` | string | no | HTTP gateway link | convenience retrieval | as above |
| `ipfs_provider` | string | no | mock-ipfs / pinata / local-ipfs | informational | none |
| `ipfs_uploaded_at` | ISO string | no | Upload time | informational | none |
| `ipfs_sha256` | hash | no | SHA-256 of uploaded content | must equal `file_hash` | none |

### Encryption fields (Stage 8, `encrypted_ipfs`)

| Field | Type | Required | Description | Verification role | Privacy risk |
|---|---|---|---|---|---|
| `is_encrypted` | bool | yes for type | Ciphertext-only upload flag | selects the encrypted procedure | none |
| `encryption_algorithm` | string | yes | e.g. AES-256-GCM | decrypt parameters | none |
| `encryption_kdf` / `encryption_kdf_iterations` | string / int | yes | Key derivation settings | decrypt parameters | none |
| `encryption_salt_hex` / `encryption_nonce_hex` | hex string | yes | PUBLIC KDF/cipher parameters | decrypt parameters | none — safe to publish |
| `encrypted_file_hash` | hash | yes | SHA-256 of the ciphertext (validator error if missing while `is_encrypted`) | recompute over the IPFS blob | none |
| `encrypted_file_name` | string | no | Local ciphertext filename | locate the blob | low |
| `encrypted_ipfs_cid` / `encrypted_ipfs_uri` / `encrypted_ipfs_gateway_url` | string | yes | Where the ciphertext lives | fetch ciphertext | low — only ciphertext is exposed |

> The password / derived key is **never** part of any schema.

## 3. BatchEvidence (`merkle_batch`)

| Field | Type | Required | Description | Verification role |
|---|---|---|---|---|
| `batch_id` | string | yes | e.g. `batch_20260703_120000` | joins batch files + proofs |
| `merkle_root` | hash | yes | Root registered on-chain | target of proof recomputation |
| `file_count` | int ≥ 1 | yes | Files in the batch | denominator for per-file cost |
| `record_type` | string | auto | `merkle_batch` (storage-level) | classification |
| `leaf_hash_algorithm` | string | auto | `SHA-256` | recompute leaves |
| `merkle_algorithm` | string | auto | `SHA-256(left || right)` | recompute root |
| `leaf_ordering` | string | auto | `normalized_relative_path_ascending` | rebuild the tree |
| `odd_leaf_strategy` | string | auto | `duplicate_last_leaf` | rebuild the tree |
| `owner_address`, `transaction_hash`, `block_number`, `block_timestamp`, `explorer_url` | — | no | On-chain registration facts | receipt cross-check |
| network fields | — | as above | same as EvidenceRecord | — |
| `gas_used`, `total_fee_*`, `cost_per_file_*` | — | no | Stage 13 cost fields | receipt cross-check |
| `batch_title`, `author`, `description` | string | no | Human metadata — **claims, not proofs** | none |

## 4. MerkleProof (`merkle_proof`)

| Field | Type | Required | Description | Verification role |
|---|---|---|---|---|
| `proof_type` | string | auto | `merkle_file_proof` | classification |
| `file_hash` | hash | yes | Leaf hash of the file | recompute from file bytes |
| `merkle_root` | hash | yes | Registered root | recomputation target |
| `leaf_index` | int ≥ 0 | yes | Leaf position | tree reconstruction |
| `proof` | array | yes | Steps `{position: "left"\|"right", hash: 0x…}`; empty list is legal (single-leaf batch) | fold with the leaf to recompute the root |
| `batch_id`, `file_name`, `relative_path` | string | no | Joins to the batch | context |
| `network_key`, `chain_id`, `contract_address`, `transaction_hash`, `explorer_url` | — | recommended | Which chain registered the root | on-chain check |

## 5. DeploymentRecord (`deployment`)

| Field | Type | Required | Description | Verification role |
|---|---|---|---|---|
| `record_type` | string | auto | `contract_deployment` | classification |
| `contract_name` | string | yes | e.g. ProofOfExistence | context |
| `network_key` | string | yes | Target network | selects RPC |
| `chain_id` | int > 0 | yes | EIP-155 chain ID | must match chain |
| `contract_address` | address | yes | Deployed address | `eth_getCode` must be non-empty |
| `deployer_address` | address | no | Deploying wallet | equals tx sender |
| `transaction_hash` | tx hash | no² | Deployment tx | fetch receipt |
| `block_number`, `block_timestamp` | int ≥ 0 | no | Inclusion facts | receipt cross-check |
| `gas_used`, `effective_gas_price_wei`, `deployment_fee_wei`, `deployment_fee_eth` | — | no | Deployment cost | receipt cross-check |
| `explorer_url`, `artifact_path`, `created_at_utc` | string | no | Convenience/context | — |

## 6. GasStudyRecord (`gas_study`)

Single measured transaction:

| Field | Type | Required | Description | Verification role |
|---|---|---|---|---|
| `study_id` | string | yes | e.g. `gas_study_20260703_120000` | groups records |
| `workflow` | string | yes | `single_file` \| `ipfs` \| `encrypted_ipfs` \| `merkle_batch` \| `deployment` | what was measured |
| `network_key` / `chain_id` | string / int > 0 | yes | Where it ran | receipt lookup |
| `transaction_hash`, `block_number` | — | no | The measured tx | fetch receipt |
| `gas_used`, `effective_gas_price_wei`, `total_fee_wei` | int ≥ 0 | no | Receipt values | recompute `gas × price` |
| `file_count` | int ≥ 1 | no | Files covered by the tx | per-file amortisation |
| `cost_per_file_wei` / `cost_per_file_eth` | — | no | `total_fee / file_count` | recompute |
| `merkle_root` / `file_hash` | hash | no | What was registered | ties cost to evidence |

The full study document (`gas_study.json`) wraps `records: [...]` plus the
study metadata; the validator recurses into every inner record.

## 7. EvidencePackage manifest (`evidence_package`)

| Field | Type | Required | Description | Verification role |
|---|---|---|---|---|
| `package_type` | string | yes | Must be `ProofOfExistenceEvidencePackage` | classification |
| `package_version` | string | auto | Package layout version | — |
| `generated_at_utc` | ISO string | auto | Packaging time | informational |
| `files` | array | yes | `{path, sha256}` for every file except manifest.json itself | recompute each checksum; any mismatch ⇒ tampered package |

## 8. Validation summary

`python -m proof_client.validate_evidence <file.json>` auto-detects the
type and checks: required fields, types, hash/address/tx formats,
`chain_id` integer/positive, non-negative gas fields, `file_count ≥ 1`,
Merkle step structure, manifest entries, encrypted-record ciphertext hash,
explorer URL/network consistency (warning), `network_key` presence
(warning), and legacy version handling (warning). Exit codes: 0 valid,
1 invalid, 2 usage/file error.
