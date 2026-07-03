# Evidence Model v1.0

**Status:** Frozen (Stage 14)
**Applies to:** all evidence produced by this Proof-of-Existence system
**Companion documents:** [Evidence Schema v1.0](evidence_schema_v1.md) ·
[Verification Standard v1.0](verification_standard_v1.md) ·
[Evidence Package Standard v1.0](evidence_package_standard_v1.md) ·
[Threat Model v1.0](threat_model_v1.md) ·
[Trust Boundary v1.0](trust_boundary_v1.md)

---

## 1. Introduction

Stages 1–13 of this project built a working proof-of-existence pipeline:
file hashing, on-chain registration, evidence JSON, a SQLite evidence
database, IPFS and encrypted IPFS storage, Merkle batch registration, PDF
certificates, evidence packages, a FastAPI service, a web dashboard,
multi-network support, deployment automation, and a gas cost study.

Stage 14 does not add pipeline features. It answers a higher-level
question:

> **What is a valid blockchain proof-of-existence evidence record — and
> what exactly does it prove?**

This document defines the evidence model: the evidence object types, their
relationships, and their proof boundaries. The model is versioned; this is
**v1.0**.

## 2. What Is Evidence in This System?

Evidence is any structured record that lets an independent third party
re-derive a cryptographic claim and check it against a public blockchain.
Every evidence object in this system shares three properties:

1. **Content-derived** — it contains at least one cryptographic hash
   computed from real bytes (a file, a ciphertext, a Merkle tree, a
   transaction receipt).
2. **Chain-anchored** — it references an on-chain fact (a registered hash,
   a deployed contract, a transaction) identified by network, contract
   address, and transaction hash.
3. **Independently verifiable** — verification requires only the evidence
   object, the underlying bytes, and access to the referenced blockchain.
   It never requires trusting this software or its operator.

## 3. Evidence Object Types

The model defines eight semantic evidence types:

| `evidence_type` | Object | Introduced |
|---|---|---|
| `single_file` | EvidenceRecord | Stage 5 |
| `ipfs` | EvidenceRecord + IPFS fields | Stage 7 |
| `encrypted_ipfs` | EvidenceRecord + encryption fields | Stage 8 |
| `merkle_batch` | BatchEvidence | Stage 9 |
| `merkle_proof` | per-file proof JSON | Stage 9 |
| `deployment` | DeploymentRecord | Stage 13 |
| `gas_study` | GasStudyRecord / gas_study.json | Stage 13 |
| `evidence_package` | package manifest.json | Stage 6 |

`record_type` (where present) remains the **storage-level** type;
`evidence_type` is the **semantic** classification. For example an
encrypted record has `record_type` semantics of an evidence record but
`evidence_type: encrypted_ipfs`.

## 4. Single-file Evidence (`single_file`)

One file → one SHA-256 hash → one on-chain `register()` transaction → one
EvidenceRecord.

**Proves:** the file whose SHA-256 equals `file_hash` existed at or before
the block timestamp of the registration transaction on the recorded
network.

**Does not prove:** that the registrant authored the file, that the file
is original or non-infringing, or that its contents are true.

## 5. IPFS Evidence (`ipfs`)

Adds an off-chain, content-addressed copy: the file is uploaded to IPFS
and the CID is recorded. The SHA-256 `file_hash` remains the primary,
on-chain evidence hash; the CID is a *retrieval pointer*, not a
replacement identifier.

**Proves:** everything `single_file` proves, plus that the IPFS CID
addresses content whose recorded SHA-256 matches the registered hash.

**Does not prove:** that IPFS nodes will keep the content available, that
the content is pinned forever, or that the uploader owns the copyright.

## 6. Encrypted IPFS Evidence (`encrypted_ipfs`)

For sensitive files. The file is encrypted locally (AES-256-GCM, key
derived from a password via PBKDF2); only the **ciphertext** is uploaded
to IPFS. Two hashes are recorded:

- `file_hash` — SHA-256 of the original plaintext (registered on-chain)
- `encrypted_file_hash` — SHA-256 of the ciphertext (identifies the IPFS
  blob)

The password and derived key are never stored anywhere in the system; only
public parameters (salt, nonce, KDF settings) are recorded.

**Proves:** the plaintext hash was registered on-chain at a point in time;
the IPFS blob is the recorded ciphertext; the plaintext can be checked
locally against `file_hash`.

**Does not prove:** that the password is secret or strong, that the
plaintext was ever published, or copyright ownership.

## 7. Merkle Batch Evidence (`merkle_batch` + `merkle_proof`)

N files → N leaf hashes → one Merkle root → **one** on-chain transaction.
Each file gets its own proof JSON (sibling-hash path from leaf to root).

**Proves:** the Merkle root existed on-chain at or before the block
timestamp; any file with a valid proof is a member of that batch.

**Does not prove:** anything about files whose proofs were not preserved
(losing a proof loses that file's verifiability, even though the root
remains on-chain); that batch files are publicly visible; that the batch
author owns every file.

## 8. Deployment Evidence (`deployment`)

Records where the ProofOfExistence contract itself lives: network,
chain ID, contract address, deployer, deployment transaction, gas cost.

**Proves:** a contract was deployed at the recorded address on the
recorded chain in the recorded transaction — all checkable via any RPC
node or explorer.

**Does not prove:** that the contract is audited, that the deployer is
trustworthy, or that the contract has no vulnerabilities.

## 9. Gas Study Evidence (`gas_study`)

Records measured costs of the evidence workflows (single-file, IPFS,
encrypted IPFS, Merkle batch) from actual transaction receipts:
`gasUsed × effectiveGasPrice`, per-file amortisation, Merkle savings.

**Proves:** under that run's conditions, those transactions cost what the
receipts say.

**Does not prove:** future costs, mainnet costs from testnet runs, or the
stability of L2 fee structures.

## 10. Evidence Relationships

```
DeploymentRecord ──(contract_address, network_key)──▶ referenced by
        │                                             every evidence record
        ▼
EvidenceRecord (single_file / ipfs / encrypted_ipfs)
        │  file_hash registered on-chain
        ▼
EvidencePackage ── manifest.json checksums ──▶ bundles record + reports
                                                + verification guides

BatchEvidence (merkle_root registered on-chain)
        │
        └──▶ MerkleProof (one per file) — file_hash ∈ tree(merkle_root)

GasStudyRecord ──(transaction_hash)──▶ documents the cost of the above
```

A verifier walks these edges in reverse: package → record → transaction →
contract → deployment.

## 11. Proof Boundaries

Every certificate, report, and package carries this notice:

> This evidence proves that the recorded cryptographic hash was registered
> on the specified blockchain network at or before the recorded block
> timestamp. It does not by itself prove copyright ownership, legal
> authorship, originality, or absence of infringement.

## 12. What the System Proves

- file hash equality (a file's SHA-256 matches the recorded hash)
- timestamped on-chain registration of a hash
- network-specific transaction existence (verifiable via RPC or explorer)
- Merkle inclusion of a file hash under a registered Merkle root
- encrypted payload integrity (ciphertext hash matches the record)
- deployment transaction existence for a recorded contract address
- gas cost as measured from actual transaction receipts

## 13. What the System Does Not Prove

- copyright ownership
- legal authorship
- originality of the content
- absence of plagiarism
- truth of the file's contents
- identity of the owner beyond a wallet address
- perpetual IPFS availability of off-chain copies
- password strength or private-key security

This distinction matters because the project touches copyright-adjacent
use cases. Overclaiming would make the system less trustworthy, not more.

## 14. Versioning

All records created from Stage 14 onward carry:

```json
{
  "evidence_model_version": "1.0",
  "schema_version": "1.0",
  "verification_standard_version": "1.0",
  "evidence_type": "single_file"
}
```

Records missing `evidence_model_version` are treated as **legacy pre-v1.0**
evidence: they validate against the same structural rules (the schema has
been backward-compatible since Stage 5) and produce a warning, never an
error. Future model revisions will bump these versions and document
migration rules here.
