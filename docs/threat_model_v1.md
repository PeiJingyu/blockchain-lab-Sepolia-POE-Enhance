# Threat Model v1.0

**Status:** Frozen (Stage 14)
**Companion:** [Trust Boundary v1.0](trust_boundary_v1.md) ·
[Evidence Model v1.0](evidence_model_v1.md)

An honest threat model states three things: what the system defends
against, what it explicitly does **not** defend against, and where the
residual risk lives. Overstating protection is itself a vulnerability in
an evidence system.

## 1. Assets

- The **original files** (possibly confidential)
- The **evidence records** (JSON, SQLite rows, packages)
- The **on-chain registrations** (hashes, Merkle roots, deployments)
- The **wallet private key** used to register
- The **encryption passwords** for encrypted-IPFS records

## 2. Threats mitigated

| Threat | Mitigation |
|---|---|
| Local file tampering after hashing | Any byte change alters the SHA-256; verification (`verify_file`, Verification Standard §1) detects the mismatch. |
| Evidence JSON inconsistency / malformed evidence | Evidence Schema v1.0 validation (`validate_evidence`) rejects bad hashes, addresses, tx hashes, types, and negative values. |
| Transaction hash mismatch / fabricated registration claims | Every record carries `tx_hash`, `contract_address`, `chain_id`; the receipt and contract state are independently checkable on-chain. |
| Wrong-network verification | Stage 12 `network_key`/`chain_id` fields pin the network; validators warn when they are missing and when explorer URLs disagree with the network. |
| Merkle proof tampering | The recomputed root must equal the registered root; forged steps or foreign proofs fail (Verification Standard §4). |
| Encrypted IPFS content substitution | `encrypted_file_hash` pins the ciphertext; AES-GCM authentication fails on modified ciphertext or wrong password. |
| Plaintext exposure of sensitive files on IPFS | Stage 8 uploads ciphertext only; packages exclude plaintext for encrypted records by default. |
| Evidence package file modification | `manifest.json` SHA-256 checksums over every file; `verify_package` detects any change. |
| Losing track of what evidence means | Version fields + Proof Boundary Notice on every certificate; `explain_evidence` renders proves / does-not-prove lists. |
| Accidental costly broadcasts | Deployments and gas studies require explicit `--confirm`; mainnet deployment is disabled by default. |

## 3. Threats NOT mitigated

| Threat | Why not / residual advice |
|---|---|
| **Stolen private key** | Whoever holds the key can register hashes as the "owner". Key custody is the user's responsibility (hardware wallet, separate key per purpose). |
| **Fake authorship claim** | Anyone can hash and register a file they did not create. The system proves *possession at a time*, not authorship — see the Proof Boundary Notice. |
| **Copyright dispute outcomes** | Legal ownership is decided by law and courts, not by hashes. Evidence here is supporting material, not a ruling. |
| **Weak or reused encryption password** | PBKDF2 slows brute force but cannot rescue a guessable password. Password policy is out of scope. |
| **Unpinned IPFS data disappearing** | IPFS availability depends on pinning economics. The on-chain proof survives; retrievability may not. Keep local copies. |
| **Malicious or lying RPC provider** | A single RPC endpoint can misreport chain state. Mitigate by cross-checking several providers/explorers — the standard says so explicitly, but the system cannot enforce it. |
| **Compromised local machine** | Malware can swap file bytes before hashing or exfiltrate passwords. The evidence pipeline cannot attest to the integrity of its own host. |
| **Smart-contract bugs** | The ProofOfExistence contract is small but unaudited; deployment records deliberately do not claim audit status. |
| **Chain reorganisations / testnet resets** | Testnet registrations can vanish with the testnet. Durable claims belong on networks with strong finality guarantees. |
| **Denial of service on the local API/dashboard** | The Stage 10/11 service is explicitly local-development software with no auth or rate limiting; do not expose it publicly. |

## 4. Attack scenarios worth rehearsing

1. **Backdated claim attempt** — an attacker registers someone else's
   published work. The registration timestamp will be *later* than any
   prior public record of the work; the system's honest boundary ("at or
   before the block timestamp") makes the failure mode explicit rather
   than hiding it.
2. **Evidence package swap** — replacing a report inside a shared package
   is caught by manifest checksums; replacing manifest + files
   consistently is caught by the certificate↔manifest hash binding and,
   ultimately, by the on-chain hash the package cannot alter.
3. **Cross-network confusion** — presenting a Base Sepolia registration
   as an Ethereum one fails `chain_id`/`network_key` checks and receipt
   lookup.

## 5. Summary

The system's security reduces to three anchors: SHA-256 collision
resistance, the referenced blockchain's integrity, and the user's custody
of keys and passwords. Everything the tooling adds — schemas, standards,
manifests, notices — exists to make those anchors *checkable* and their
limits *explicit*.
