# Blockchain Proof-of-Existence Evidence System

**Version 1.0.0 — Local-First Blockchain Proof-of-Existence Evidence System**

> 🎓 **Learning project** — a local-first blockchain proof-of-existence
> evidence system, built stage by stage as a Solidity + Python + Web3
> engineering exercise. Not a production copyright registration product.

## What This Project Does

Compute a file's SHA-256 hash, register it on an Ethereum network
(Sepolia / Base Sepolia / local Anvil), and manage the resulting
**evidence**: versioned JSON records, PDF certificates, portable evidence
packages, IPFS and encrypted-IPFS copies, Merkle batches with per-file
proofs, deployment records and gas studies — all runnable as a packaged
local app (`poe-app`) with a web dashboard.

## What It Proves and Does Not Prove

An evidence record proves that a specific **hash** was registered on a
specific chain at a specific time by a specific address. It does **not**
prove legal authorship, copyright ownership, originality, or absence of
infringement. Details: [docs/evidence_model_v1.md](docs/evidence_model_v1.md)
and [docs/verification_standard_v1.md](docs/verification_standard_v1.md).

## Quick Start

```bash
cd python-client
python -m venv .venv && source .venv/bin/activate
pip install -e .
poe-app init
poe-app doctor
poe-app run
```

Then open <http://127.0.0.1:8000/> (dashboard) and
<http://127.0.0.1:8000/docs> (API docs).
More: [QUICKSTART.md](QUICKSTART.md) · [INSTALL.md](INSTALL.md)

> **Local-only Notice:** This application is designed for local use on
> 127.0.0.1. Do not expose it directly to the public internet without
> adding authentication, authorization, and additional security controls.
> See [SECURITY.md](SECURITY.md).

## Documentation

| Document | Purpose |
|----------|---------|
| [QUICKSTART.md](QUICKSTART.md) | Fastest path to a running system |
| [INSTALL.md](INSTALL.md) | Full installation + troubleshooting |
| [SECURITY.md](SECURITY.md) | Trust model, key handling, boundaries |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Layers, data flow, design principles |
| [CHANGELOG.md](CHANGELOG.md) | Release history |
| [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) | Release gate |
| [MAINTENANCE.md](MAINTENANCE.md) | Versioning + evidence compatibility promise |
| [ROADMAP.md](ROADMAP.md) | v1.0 line and post-v1.0 ideas |
| [docs/v1_scope.md](docs/v1_scope.md) | Frozen v1.0 feature boundary |
| [examples/](examples/README.md) | Schema-validated example evidence |

### Tech Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| Smart contract | Solidity 0.8.24 / Foundry | ProofOfExistence contract |
| Client | Python 3.11+ / web3.py | File registration, verification, evidence management |
| Service | FastAPI + Jinja2 | Local API + web dashboard |
| Concepts | C++ | Blockchain fundamentals and data structures |
| Networks | Sepolia, Base Sepolia, Anvil | Testnet/local deployment and interaction |

## Project Structure

```
blockchain-lab-Sepolia-POE-Enhance/
│
├── contracts/                  # Solidity smart contracts (Foundry)
│   ├── src/ProofOfExistence.sol
│   ├── test/
│   ├── foundry.toml
│   └── .env.example
│
├── python-client/              # Python client toolkit
│   ├── proof_client/           # Core package
│   │   ├── config.py           #   Unified configuration management
│   │   ├── hash_file.py        #   SHA-256 hash computation
│   │   ├── wallet.py           #   Web3 connection & wallet management
│   │   ├── contract_client.py  #   Contract call wrappers
│   │   ├── evidence_schema.py  #   Evidence data structure (dataclass)
│   │   ├── evidence_store.py   #   Evidence JSON persistence
│   │   ├── evidence_repository.py  # Evidence SQLite persistence
│   │   ├── register_file.py    #   Register a file on-chain
│   │   ├── verify_file.py      #   Verify on-chain registration status
│   │   ├── batch_register.py   #   Batch registration
│   │   ├── generate_report.py  #   Markdown proof report generator
│   │   ├── query_evidence.py   #   Query evidence records
│   │   ├── report_template.py  #   Stage 6: shared certificate content
│   │   ├── pdf_report.py       #   Stage 6: PDF certificate generator
│   │   ├── manifest.py         #   Stage 6: SHA-256 manifest + integrity check
│   │   ├── verification_guide.py   # Stage 6: third-party verification guide
│   │   ├── package_exporter.py #   Stage 6: assemble evidence package + ZIP
│   │   ├── export_package.py   #   Stage 6: CLI to export packages
│   │   ├── verify_package.py   #   Stage 6: CLI to verify package integrity
│   │   ├── ipfs_client.py      #   Stage 7: IPFS clients (mock + Pinata) + helpers
│   │   ├── ipfs_upload.py      #   Stage 7: CLI to upload a file to IPFS
│   │   ├── ipfs_download.py    #   Stage 7: CLI to download a file by CID
│   │   ├── verify_ipfs.py      #   Stage 7: CLI to verify IPFS content vs hash
│   │   ├── crypto_utils.py     #   Stage 8: AES-256-GCM + PBKDF2 primitives
│   │   ├── encrypt_file.py     #   Stage 8: CLI to encrypt a file locally
│   │   ├── decrypt_file.py     #   Stage 8: CLI to decrypt a file
│   │   ├── encrypted_ipfs.py   #   Stage 8: encrypt-then-upload to IPFS
│   │   ├── verify_encrypted_ipfs.py  # Stage 8: download, decrypt, verify
│   │   ├── merkle_tree.py      #   Stage 9: Merkle tree construction + proof
│   │   ├── merkle_evidence.py  #   Stage 9: batch evidence data structures
│   │   ├── merkle_report.py    #   Stage 9: batch Markdown + PDF certificate
│   │   ├── batch_merkle_register.py  # Stage 9: batch registration CLI
│   │   ├── verify_merkle_proof.py    # Stage 9: per-file Merkle proof verify CLI
│   │   ├── network_config.py   #   Stage 12: multi-network JSON config layer
│   │   ├── network_context.py  #   Stage 12/13: validated Web3 contexts + address resolution
│   │   ├── deploy_contract.py  #   Stage 13: contract deployment CLI
│   │   ├── deployment_record.py       # Stage 13: deployment record schema
│   │   ├── deployment_repository.py   # Stage 13: deployment SQLite repository
│   │   ├── gas_cost.py         #   Stage 13: gas cost calculation
│   │   ├── gas_study.py        #   Stage 13: standardised gas study CLI
│   │   ├── gas_report.py       #   Stage 13: gas study Markdown/PDF reports
│   │   ├── generate_gas_samples.py    # Stage 13: deterministic sample files
│   │   ├── evidence_model.py   #   Stage 14: Evidence Model v1.0 (types, boundaries)
│   │   ├── evidence_validator.py      # Stage 14: Evidence Schema v1.0 validation
│   │   ├── validate_evidence.py       # Stage 14: validation CLI
│   │   ├── verification_standard.py   # Stage 14: programmatic verification standard
│   │   ├── evidence_explainer.py      # Stage 14: human-readable evidence explanations
│   │   ├── explain_evidence.py        # Stage 14: explainer CLI alias
│   │   ├── app.py              #   Stage 15: python -m proof_client.app entry point
│   │   ├── app_cli.py          #   Stage 15: unified poe-app CLI
│   │   ├── app_paths.py        #   Stage 15: app home directory resolution
│   │   ├── app_config.py       #   Stage 15: local_config.json + init workflow
│   │   ├── app_health.py       #   Stage 15: doctor / readiness grading
│   │   ├── backup_restore.py   #   Stage 15: evidence backup & safe restore
│   │   ├── app_logging.py      #   Stage 15: rotating app/api/error logs
│   │   ├── version.py          #   Stage 15: unified version information
│   │   ├── test_all.py         #   Full module test suite
│   │   ├── test_stage6.py      #   Stage 6 test suite
│   │   ├── test_stage7.py      #   Stage 7 test suite (IPFS)
│   │   ├── test_stage8.py      #   Stage 8 test suite (encrypted IPFS)
│   │   └── test_stage9.py      #   Stage 9 test suite (Merkle batch)
│   ├── api/                    # Stage 10: FastAPI evidence service
│   │   ├── main.py            #   App factory + routers + error envelope
│   │   ├── services.py        #   Adapter layer over proof_client
│   │   ├── schemas.py         #   Pydantic request/response models
│   │   ├── routes_*.py        #   Health/Files/Register/Verify/Evidence/Packages/Batches
│   │   └── test_stage10_api.py #  Stage 10 test suite (FastAPI)
│   ├── abi/ProofOfExistence.json
│   ├── works/                  #   Files to register
│   ├── uploads/                #   Stage 10: API file uploads
│   ├── evidence/               #   Generated evidence JSON files
│   │   └── batches/            #   Stage 9: batch Merkle evidence dirs
│   ├── reports/                #   Generated proof reports
│   │   └── batches/            #   Stage 9: batch Markdown + PDF certificates
│   ├── packages/               #   Generated evidence packages (ZIP)
│   │   └── batches/            #   Stage 9: batch evidence package ZIPs
│   ├── .env.example
│   ├── pyproject.toml          #   Stage 15: poe-evidence-app package + poe-app entry point
│   └── requirements.txt
│
├── scripts/                    # Stage 15: install_dev.sh / run_app.sh / check_app.sh
│
├── cpp-core/                   # C++ blockchain concept learning
│
├── docs/                       # Design documents
│   ├── proof_of_existence_design.md
│   ├── evidence_package.md
│   └── ...
│
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.12+
- [Foundry](https://getfoundry.sh/) (for contract compilation and deployment)
- Sepolia testnet ETH (available from the [Alchemy faucet](https://www.alchemy.com/faucets/ethereum-sepolia))
- Alchemy / Infura RPC API Key

### 1. Clone the repository

```bash
git clone https://github.com/Jeremy-Pei/blockchain-lab-Sepolia-POE-Enhance.git
cd blockchain-lab-Sepolia-POE-Enhance
```

### 2. Configure environment variables

```bash
# Python client
cd python-client
cp .env.example .env
# Edit .env and fill in your RPC_URL, PRIVATE_KEY, and CONTRACT_ADDRESS
nano .env

# Create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Usage

```bash
cd python-client
export PYTHONPATH=.

# Compute a file hash
python -m proof_client.hash_file works/sample_work.txt

# Register a file on-chain
python -m proof_client.register_file works/sample_work.txt

# Verify a file
python -m proof_client.verify_file works/sample_work.txt

# Batch-register all files in works/
python -m proof_client.batch_register

# Generate a proof report
python -m proof_client.generate_report <file_hash>
python -m proof_client.generate_report --all

# Query evidence records
python -m proof_client.query_evidence --all
python -m proof_client.query_evidence --hash <file_hash>
python -m proof_client.query_evidence --owner <address>
python -m proof_client.query_evidence --stats
```

### 4. Run tests

```bash
cd python-client
export PYTHONPATH=.

# Local tests only (no on-chain calls, 49 test cases)
python -m proof_client.test_all

# Stage 6: PDF, ZIP package, manifest, verification guide (90 test cases)
python -m proof_client.test_stage6

# Stage 7: IPFS upload/download, CID, verify_ipfs, package metadata (79 test cases)
python -m proof_client.test_stage7

# Stage 8: AES-256-GCM encryption, encrypted IPFS, verify_encrypted_ipfs (75 test cases)
python -m proof_client.test_stage8

# Stage 9: Merkle batch registration, proofs, package, verify CLI (84 test cases)
python -m proof_client.test_stage9

# Stage 10: FastAPI evidence service endpoints (90 test cases)
python -m api.test_stage10_api

# Stage 11: Web evidence dashboard (78 test cases)
python -m api.test_stage11_dashboard

# Stage 12: Multi-network support — core (90 test cases)
python -m proof_client.test_stage12_networks

# Stage 12: Multi-network support — API (55 test cases)
python -m api.test_stage12_networks_api

# Stage 13: Deployment automation (86 test cases)
python -m proof_client.test_stage13_deployment

# Stage 13: Gas cost model (65 test cases)
python -m proof_client.test_stage13_gas_cost

# Stage 13: Gas study & reports (89 test cases)
python -m proof_client.test_stage13_gas_study

# Stage 13: Deployment API (46 test cases)
python -m api.test_stage13_deployment_api

# Stage 13: Gas study API (41 test cases)
python -m api.test_stage13_gas_api

# Stage 13: Deploy & gas dashboard pages (46 test cases)
python -m api.test_stage13_dashboard

# Stage 14: Evidence model core (87 test cases)
python -m proof_client.test_stage14_evidence_model

# Stage 14: Evidence schema validator (84 test cases)
python -m proof_client.test_stage14_evidence_validator

# Stage 14: Verification standard (48 test cases)
python -m proof_client.test_stage14_verification_standard

# Stage 14: Evidence model API (46 test cases)
python -m api.test_stage14_evidence_model_api

# Stage 14: Evidence model dashboard pages (30 test cases)
python -m api.test_stage14_dashboard

# Stage 15: App home & paths (40 test cases)
python -m proof_client.test_stage15_app_paths

# Stage 15: App config & init (29 test cases)
python -m proof_client.test_stage15_app_config

# Stage 15: Health checks / doctor (36 test cases)
python -m proof_client.test_stage15_app_health

# Stage 15: Backup & restore (48 test cases)
python -m proof_client.test_stage15_backup_restore

# Stage 15: poe-app CLI (51 test cases)
python -m proof_client.test_stage15_app_cli

# Stage 15: System API (56 test cases)
python -m api.test_stage15_system_api

# Stage 15: Dashboard system pages (47 test cases)
python -m api.test_stage15_dashboard_system

# Stage 16: Release metadata & examples (60 test cases)
python -m proof_client.test_stage16_release_metadata

# Stage 16: Backup/restore hardening (44 test cases)
python -m proof_client.test_stage16_backup_restore_hardening

# Stage 16: Automated security review (28 test cases)
python -m proof_client.test_stage16_security_review

# Stage 16: API release hardening (50 test cases)
python -m api.test_stage16_api_hardening

# Stage 16: Dashboard release hardening (46 test cases)
python -m api.test_stage16_dashboard_hardening

# Stage 17: v1.0.0 release metadata + regressions (52 test cases)
python -m proof_client.test_stage17_v1_release

# Or run every suite in one command:
../scripts/run_all_tests.sh

# Fast critical-path check:
../scripts/smoke_test.sh

# Include on-chain tests (requires Sepolia ETH, consumes gas)
python -m proof_client.test_all --chain
```

| Suite | Tests |
|-------|-------|
| Core (`test_all`) | 49 |
| Stage 6 (`test_stage6`) | 90 |
| Stage 7 (`test_stage7`) | 79 |
| Stage 8 (`test_stage8`) | 75 |
| Stage 9 (`test_stage9`) | 84 |
| Stage 10 (`api.test_stage10_api`) | 90 |
| Stage 11 (`api.test_stage11_dashboard`) | 78 |
| Stage 12 core (`proof_client.test_stage12_networks`) | 90 |
| Stage 12 API (`api.test_stage12_networks_api`) | 55 |
| Stage 13 deployment (`proof_client.test_stage13_deployment`) | 86 |
| Stage 13 gas cost (`proof_client.test_stage13_gas_cost`) | 65 |
| Stage 13 gas study (`proof_client.test_stage13_gas_study`) | 89 |
| Stage 13 deployment API (`api.test_stage13_deployment_api`) | 46 |
| Stage 13 gas API (`api.test_stage13_gas_api`) | 41 |
| Stage 13 dashboard (`api.test_stage13_dashboard`) | 46 |
| Stage 14 evidence model (`proof_client.test_stage14_evidence_model`) | 87 |
| Stage 14 validator (`proof_client.test_stage14_evidence_validator`) | 84 |
| Stage 14 verification standard (`proof_client.test_stage14_verification_standard`) | 48 |
| Stage 14 API (`api.test_stage14_evidence_model_api`) | 46 |
| Stage 14 dashboard (`api.test_stage14_dashboard`) | 30 |
| Stage 15 app paths (`proof_client.test_stage15_app_paths`) | 40 |
| Stage 15 app config (`proof_client.test_stage15_app_config`) | 29 |
| Stage 15 health / doctor (`proof_client.test_stage15_app_health`) | 36 |
| Stage 15 backup & restore (`proof_client.test_stage15_backup_restore`) | 48 |
| Stage 15 CLI (`proof_client.test_stage15_app_cli`) | 51 |
| Stage 15 system API (`api.test_stage15_system_api`) | 56 |
| Stage 15 dashboard system (`api.test_stage15_dashboard_system`) | 47 |
| Stage 16 release metadata (`proof_client.test_stage16_release_metadata`) | 60 |
| Stage 16 backup hardening (`proof_client.test_stage16_backup_restore_hardening`) | 44 |
| Stage 16 security review (`proof_client.test_stage16_security_review`) | 28 |
| Stage 16 API hardening (`api.test_stage16_api_hardening`) | 50 |
| Stage 16 dashboard hardening (`api.test_stage16_dashboard_hardening`) | 46 |
| Stage 17 v1.0.0 release (`proof_client.test_stage17_v1_release`) | 52 |
| **Total** | **1945** |

## Evidence Package (Stage 6)

Stage 6 turns a raw on-chain registration into a **self-contained, independently
verifiable evidence package** — a single ZIP that a third party can check without
trusting (or even running) this software.

```bash
cd python-client
export PYTHONPATH=.

# Export a verifiable evidence package (ZIP) for one registration
python -m proof_client.export_package --hash <file_hash>
python -m proof_client.export_package --id   <row_id>
python -m proof_client.export_package --all

# Verify a package's integrity (works on a .zip or an extracted folder)
python -m proof_client.verify_package packages/evidence_package_<date>_<short>.zip
```

Each package contains the original file, a machine-readable evidence JSON, Markdown +
PDF certificates, a step-by-step third-party verification guide, and a `manifest.json`
of SHA-256 checksums that makes any post-generation tampering detectable:

```
evidence_package_<date>_<short>/
├── original/        # copy of the registered work file
├── evidence/        # machine-readable on-chain evidence record (JSON)
├── reports/         # human-readable certificate (Markdown + PDF)
├── verification/    # third-party verification guide + copy-paste commands
├── manifest.json    # SHA-256 checksum of every file in the package
└── README.md        # package overview + quick verification steps
```

📄 Full design and verification model: [docs/stage6_evidence_package_system.md](docs/stage6_evidence_package_system.md)

## IPFS Integration (Stage 7)

> 🏷️ Release: [**v0.7.0 — IPFS Integration for Off-Chain Content-Addressed Storage**](https://github.com/Jeremy-Pei/blockchain-lab-Sepolia-POE-Enhance/releases/tag/v0.7.0)

Stage 7 adds an **off-chain, content-addressed storage layer**. The file (or an
encrypted copy) is uploaded to IPFS, and the resulting `ipfs://<CID>` becomes the
on-chain `uri` — so a third party can re-obtain the original bytes, not just the
hash. **The smart contract is unchanged**; its `uri` field was always meant for an
off-chain pointer.

```bash
cd python-client
export PYTHONPATH=.

# Upload a file to IPFS (prints CID, ipfs:// URI, gateway URL, SHA-256)
python -m proof_client.ipfs_upload works/sample_work.txt

# Register on-chain AND pin to IPFS in one step (uri becomes ipfs://<CID>)
python -m proof_client.register_file works/sample_work.txt --upload-ipfs

# Download a file from IPFS by CID
python -m proof_client.ipfs_download <CID> -o downloads/sample_work.txt

# Verify IPFS content against the registered hash
python -m proof_client.verify_ipfs --cid <CID> --expected-hash 0x<hash>
python -m proof_client.verify_ipfs --hash 0x<file_hash>
```

A provider is selected by `IPFS_PROVIDER` (default `mock`, a local network-free
content store ideal for tests; `pinata` uses the Pinata pinning service and needs
`PINATA_JWT`). When a record has a CID, evidence packages gain an `ipfs/` folder
(`ipfs_metadata.json` + `ipfs_gateway_links.txt`), the certificate gains an
**Off-Chain Storage (IPFS)** section, and the verification guide gains
**Step 4 — Verify the IPFS Content**.

> ⚠️ **Privacy:** Do not upload private or sensitive files to public IPFS without
> encryption. For sensitive works, upload an *encrypted copy* rather than the raw
> original. The SHA-256 hash — not the CID — remains the primary evidence hash.

📄 Full design, workflow, and privacy notes: [docs/stage7_ipfs_integration.md](docs/stage7_ipfs_integration.md)

## Encrypted IPFS (Stage 8)

Stage 8 makes the Stage 7 privacy warning actionable. A sensitive file can be
**encrypted locally before** being uploaded to IPFS, so a public gateway only ever
stores ciphertext. The smart contract still registers the **original** file's
SHA-256 hash, while the `uri` field points to the encrypted IPFS CID.

```bash
cd python-client
export PYTHONPATH=.

# Encrypt / decrypt a file locally (password is prompted, never taken from argv)
python -m proof_client.encrypt_file works/my_paper.pdf --output encrypted/my_paper.pdf.enc
python -m proof_client.decrypt_file encrypted/my_paper.pdf.enc \
    --metadata encrypted/my_paper.pdf.enc.metadata.json --output decrypted/my_paper.pdf

# Register on-chain AND upload an ENCRYPTED copy in one step
# (registers the ORIGINAL hash; uri becomes the ciphertext's ipfs://<CID>)
python -m proof_client.register_file works/my_paper.pdf --upload-ipfs --encrypt-before-ipfs

# Verify: download ciphertext, decrypt, recompute the original hash, check on-chain
python -m proof_client.verify_encrypted_ipfs --hash 0x<original_file_hash>
```

Encryption is **AES-256-GCM** with a **PBKDF2-HMAC-SHA256** (600k iterations)
password-derived key, a random 16-byte salt and 12-byte nonce per file. The
ciphertext is authenticated, so a wrong password or any tampering fails on
decrypt. Encrypted records gain an `encrypted/` folder in their evidence package,
an **Encrypted Off-Chain Storage** section in the certificate, and
**Step 5 — Verify Encrypted IPFS Content** in the verification guide; by default
an encrypted package **excludes** the plaintext original.

> 🔐 **The password or encryption key is never stored** in the evidence record,
> the database, the certificate, or the package. If the password is lost, the
> encrypted file cannot be recovered by this system. This is an educational
> prototype and has not been professionally audited.

📄 Full design, threat model, and verification: [docs/stage8_encrypted_ipfs.md](docs/stage8_encrypted_ipfs.md)

## Merkle Batch Registration (Stage 9)

Stage 9 makes registration **scalable and gas-efficient**. Instead of one
blockchain transaction per file, many file hashes are combined into a single
**Merkle tree**, and only the **Merkle root** is registered on-chain. Each file
receives an independent **Merkle proof** so any third party can verify that a
specific file was part of the registered batch.

```
many files
→ many SHA-256 hashes
→ Merkle tree
→ Merkle root
→ one blockchain transaction
→ one proof per file
```

```bash
cd python-client
export PYTHONPATH=.

# Register a batch of files (Merkle root goes on-chain; one proof per file)
python -m proof_client.batch_merkle_register works/ \
    --title "My Evidence Batch" \
    --author "Author Name" \
    --description "Batch proof-of-existence for multiple works."

# Recurse into sub-directories
python -m proof_client.batch_merkle_register works/ --recursive

# Dry-run: build tree and evidence without a blockchain transaction
python -m proof_client.batch_merkle_register works/ --dry-run

# Verify that one file belongs to a registered batch (local only)
python -m proof_client.verify_merkle_proof \
    --file works/paper.pdf \
    --proof evidence/batches/<batch_id>/proofs/paper.pdf.proof.json

# Verify with on-chain confirmation
python -m proof_client.verify_merkle_proof \
    --file works/paper.pdf \
    --proof evidence/batches/<batch_id>/proofs/paper.pdf.proof.json \
    --chain
```

**Merkle tree rules** (fully documented in each `batch_evidence.json` so any
verifier can reproduce them independently):

| Parameter | Rule |
|-----------|------|
| Leaf hash | SHA-256 of file bytes |
| Leaf ordering | Normalised relative path, ascending lexicographic |
| Internal node | SHA-256(left\_bytes \|\| right\_bytes) |
| Odd-level padding | Duplicate the last node |
| Hash encoding | 0x-prefixed lowercase hex |

The batch package mirrors the single-file package structure:

```
merkle_batch_package_<date>_<short>/
├── original/          # copies of registered files
├── batch/             # batch_evidence.json, merkle_tree.json, leaves.json
├── proofs/            # one <file>.proof.json per file
├── reports/           # batch_certificate.md + batch_certificate.pdf
├── verification/      # batch_verification_guide.md + commands
├── manifest.json      # SHA-256 checksums for every file in the package
└── README.md
```

> **What this proves:** A Merkle proof verifies that a file hash was included in
> a registered batch root. It does not prove legal authorship, copyright
> ownership, or originality.

📄 Full design: [docs/stage9_merkle_batch_registration.md](docs/stage9_merkle_batch_registration.md)

## Web Evidence Dashboard (Stage 11)

Stage 11 adds a **local browser-based dashboard** on top of the Stage 10
FastAPI service.  The dashboard provides pages for file hashing, registration,
verification, Merkle proof verification, evidence browsing, batch browsing, and
package downloads — all without leaving the browser.

```bash
cd python-client
PYTHONPATH=. .venv/bin/uvicorn api.main:app --reload
```

Open the dashboard:

```
http://127.0.0.1:8000/
```

Open API docs:

```
http://127.0.0.1:8000/docs
```

Run Stage 11 tests:

```bash
PYTHONPATH=. .venv/bin/python -m api.test_stage11_dashboard
# Stage 11 Dashboard Tests: 78/78 passed
```

> ⚠️ **Local development only.** The dashboard does not implement
> authentication. Do **not** expose it directly to the public internet.

📄 Full design: [docs/stage11_web_dashboard.md](docs/stage11_web_dashboard.md)

## Multi-Network Evidence Support (Stage 12)

Stage 12 upgrades the system from Sepolia-only to a **network-aware evidence framework**. The CLI, API, and dashboard can all select any EVM-compatible network at registration and verification time.

Supported networks out of the box:

| Key            | Display Name      | Chain ID |
|----------------|-------------------|----------|
| `anvil`        | Anvil Local       | 31337    |
| `sepolia`      | Ethereum Sepolia  | 11155111 |
| `base_sepolia` | Base Sepolia      | 84532    |

### Environment Setup

```bash
# .env
DEFAULT_NETWORK=sepolia
SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/YOUR_KEY
SEPOLIA_CONTRACT_ADDRESS=0x...
ANVIL_RPC_URL=http://127.0.0.1:8545
ANVIL_CONTRACT_ADDRESS=0x...
BASE_SEPOLIA_RPC_URL=https://base-sepolia.g.alchemy.com/v2/YOUR_KEY
BASE_SEPOLIA_CONTRACT_ADDRESS=0x...
```

### CLI Usage

```bash
# Register on Anvil (local dev)
python -m proof_client.register_file paper.pdf --network anvil

# Register on Base Sepolia
python -m proof_client.register_file paper.pdf --network base-sepolia

# Verify — uses stored network_key from evidence record
python -m proof_client.verify_file paper.pdf

# Batch register on Anvil
python -m proof_client.batch_merkle_register works/ --network anvil
```

### API Network Endpoints

```
GET /networks              → list all enabled networks
GET /networks/current      → current default network
GET /networks/{key}        → single network info (404 if unknown)
```

All existing endpoints accept an optional `network` form field.

### Run Stage 12 Tests

```bash
PYTHONPATH=. .venv/bin/python -m proof_client.test_stage12_networks
# Stage 12 Results: 90/90 passed, 0 failed

PYTHONPATH=. .venv/bin/python -m api.test_stage12_networks_api
# Stage 12 API Results: 55/55 passed, 0 failed
```

### Adding a New Network

1. Create `python-client/networks/my_chain.json`
2. Set `MY_CHAIN_RPC_URL` and `MY_CHAIN_CONTRACT_ADDRESS` in `.env`
3. The system discovers the file at startup — no code changes needed

📄 Full design: [docs/stage12_multi_network_support.md](docs/stage12_multi_network_support.md)

## Deployment Automation and Gas Cost Study (Stage 13)

Stage 13 adds contract deployment automation and gas cost measurement. The
system can deploy the ProofOfExistence contract to a selected configured
network, store deployment records, resolve contract addresses from deployment
history, and generate gas cost reports for different evidence workflows.

This stage connects the multi-network support from Stage 12 with practical
cost analysis: Stage 12 answers *where the proof lives*; Stage 13 answers
*what it costs to put it there*.

### Deploy the Contract

```bash
cd contracts && forge build && cd ..
cd python-client
export PYTHONPATH=.

# Validate config, wallet, artifact and gas estimate — broadcasts nothing
python -m proof_client.deploy_contract --network anvil --dry-run

# Deploy (requires --confirm because it spends native tokens)
python -m proof_client.deploy_contract --network anvil --confirm
python -m proof_client.deploy_contract --network base-sepolia --confirm

# Deploy and write the address into .env
python -m proof_client.deploy_contract --network base-sepolia --confirm --update-env
```

Deployments are recorded in SQLite. Contract addresses now resolve in order:
`.env` env var → latest deployment record → clear error. Mainnet deployment
is **disabled by default** (`--allow-mainnet` to override), and the private
key is never printed or stored.

### Run a Gas Study

```bash
# Measure single-file vs Merkle batch registration cost
python -m proof_client.gas_study --network base-sepolia --batch-size 10 --confirm

# Optional workflows
python -m proof_client.gas_study --network sepolia --batch-size 5 \
    --include-ipfs --include-encrypted-ipfs --confirm
```

Each study writes `gas_study.json` / `.csv` / `.md` / `_report.pdf` under
`reports/gas_studies/<study_id>/`, including per-workflow cost-per-file and the
Merkle savings percentage
(`savings = 1 − merkle_cost_per_file / single_file_cost_per_file`).

### API & Dashboard

```
GET  /deployments                    deployment history
GET  /deployments/latest?network=k   latest deployment for a network
POST /deployments/deploy             deploy (requires confirm=true)
GET  /gas/studies                    list gas studies
GET  /gas/studies/{id}               study + summaries + Merkle savings
GET  /gas/studies/{id}/report        download md | json | csv | pdf
POST /gas/studies/run                run a study (requires confirm=true)
```

Dashboard pages: `/dashboard/deploy`, `/dashboard/deployments`,
`/dashboard/gas-study`, `/dashboard/gas-studies` — every transaction-
broadcasting form has a mandatory confirm checkbox.

📄 Full design: [docs/stage13_deployment_and_gas_study.md](docs/stage13_deployment_and_gas_study.md)

## Evidence Model and Verification Standard (Stage 14)

Stage 14 formalizes the evidence model used by the Proof-of-Existence system.
It introduces **Evidence Model v1.0**, **Evidence Schema v1.0**,
**Verification Standard v1.0**, a Proof Boundary Notice, a Threat Model, and
a Trust Boundary — turning the project from a feature-rich pipeline into a
documented, verifiable evidence standard.

Stage 13 answers *what it costs* to put a proof on-chain; Stage 14 answers
*what that proof means — and what it does not prove*.

Every record now carries version metadata and a semantic evidence type
(`single_file`, `ipfs`, `encrypted_ipfs`, `merkle_batch`, `merkle_proof`,
`deployment`, `gas_study`, `evidence_package`). Records created before
Stage 14 remain fully supported as legacy pre-v1.0 evidence.

### Validate and Explain Evidence

```bash
cd python-client
export PYTHONPATH=.

# Validate any evidence JSON against Evidence Schema v1.0
python -m proof_client.validate_evidence evidence/evidence_<hash8>.json

# Translate evidence into plain language: what it proves / does not prove
python -m proof_client.explain_evidence evidence/evidence_<hash8>.json
```

Every certificate now includes a **Proof Boundary Notice**:

> This evidence proves that the recorded cryptographic hash was registered on
> the specified blockchain network at or before the recorded block timestamp.
> It does not by itself prove copyright ownership, legal authorship,
> originality, or absence of infringement.

### API & Dashboard

```
GET  /evidence-model                        evidence model summary
GET  /evidence-model/schema                 field-level schema
GET  /evidence-model/verification-standard  verification procedures
GET  /evidence-model/proof-boundaries       per-type proof boundaries
POST /evidence-model/validate               validate an evidence JSON body
POST /evidence-model/explain                explain an evidence JSON body
GET  /evidence-model/explain/{file_hash}    explain a stored record
```

Dashboard pages: `/dashboard/evidence-model`,
`/dashboard/verification-standard`, and an "Explain Evidence" button on
every evidence detail page.

### Standards Documents

| Document | Content |
|---|---|
| [docs/evidence_model_v1.md](docs/evidence_model_v1.md) | Evidence types, relationships, proof boundaries |
| [docs/evidence_schema_v1.md](docs/evidence_schema_v1.md) | Field-level schema definitions |
| [docs/verification_standard_v1.md](docs/verification_standard_v1.md) | Third-party verification procedures |
| [docs/evidence_package_standard_v1.md](docs/evidence_package_standard_v1.md) | Package layout and manifest rules |
| [docs/threat_model_v1.md](docs/threat_model_v1.md) | Threats mitigated / not mitigated |
| [docs/trust_boundary_v1.md](docs/trust_boundary_v1.md) | Trusted / semi-trusted / untrusted components |

📄 Full design: [docs/stage14_evidence_model_documentation.md](docs/stage14_evidence_model_documentation.md)

## Stage 15 — Local Evidence Application Packaging

Stage 15 packages the proof-of-existence system into a **local-first
evidence application**. It introduces a unified application CLI
(`poe-app`), a standard local data directory (`~/.poe-app`, overridable
via `POE_APP_HOME`), an initialization workflow, health checks with
readiness grading, backup and restore, a system status API, dashboard
system pages, and install/run scripts.

The goal is to make the project easier to install, run, inspect, and
preserve.

### Quick Start (packaged app)

```bash
cd python-client
pip install -e .
poe-app init
poe-app doctor
poe-app run
```

Then open <http://127.0.0.1:8000/> — or use the helper scripts
`scripts/install_dev.sh`, `scripts/run_app.sh`, `scripts/check_app.sh`.

### poe-app CLI

```
poe-app init       initialise app home, config file, database
poe-app run        start FastAPI + dashboard (default 127.0.0.1:8000)
poe-app status     show version, paths and quick state
poe-app doctor     health checks + readiness grading (--check-rpc probes RPC)
poe-app backup     create a backup zip (never includes .env / keys)
poe-app restore    restore from a backup zip (requires --confirm)
poe-app version    show all version fields (--json)
```

Doctor readiness levels: `NOT_READY` → `READY_FOR_LOCAL_USE` →
`READY_FOR_CHAIN_READ` → `READY_FOR_CHAIN_WRITE` → `READY_FOR_DEPLOYMENT`.

### System API & Dashboard

```
GET  /system/status     GET  /system/version    GET  /system/paths
GET  /system/doctor     GET  /system/backups    POST /system/backup
POST /system/restore    (requires {"confirm": true})
```

Dashboard pages: `/dashboard/system`, `/dashboard/settings` (read-only,
secrets shown as configured yes/no), `/dashboard/backup`,
`/dashboard/about`.

> **Local-only Notice:** This application is designed to run on
> 127.0.0.1 for local evidence management. Do not bind it to 0.0.0.0 or
> expose it to the public internet without adding authentication and
> access control.

📄 Full design: [docs/stage15_local_application_packaging.md](docs/stage15_local_application_packaging.md)

## Stage 16 — v1.0 Release Candidate Preparation

Stage 16 prepares the project for a v1.0 release candidate. It focuses on
release hardening, documentation consolidation, security review,
installation verification, example evidence packages, smoke tests, and
release readiness checks.

This stage does not add new proof mechanisms. Instead, it ensures that the
system can be installed, tested, explained, backed up, and released
consistently.

Highlights:

- **Scope freeze** — [docs/v1_scope.md](docs/v1_scope.md) fixes what v1.0
  does and does not include.
- **Release docs** — CHANGELOG, RELEASE_CHECKLIST, SECURITY, INSTALL,
  QUICKSTART, ARCHITECTURE, ROADMAP at the repository root.
- **Examples** — `examples/` holds one schema-validated artifact per
  evidence type (the Merkle example is genuinely recomputable), with no
  secrets.
- **Release scripts** — `scripts/run_all_tests.sh`,
  `scripts/smoke_test.sh`, `scripts/check_release_ready.sh`,
  `scripts/check_versions.py`.
- **Hardening** — registration endpoints and the dashboard register form
  now require explicit confirmation before broadcasting a transaction;
  backup/restore, API and dashboard gained release-grade test suites
  (228 new checks).
- **Reviews** — [security review](docs/security_review_v0.16.0.md),
  [evidence model consistency review](docs/evidence_model_consistency_review.md),
  [install verification](docs/install_verification_v0.16.0.md).

📄 Full design: [docs/stage16_release_hardening.md](docs/stage16_release_hardening.md)

## FastAPI Evidence Service (Stage 10)

Stage 10 exposes the Proof-of-Existence toolkit as a local **FastAPI** service.
The existing CLI workflows are wrapped into HTTP endpoints for file hashing,
registration, verification, evidence query, package export, and Merkle batch
operations — so other programs (and a future Web Dashboard) can drive the
system over REST. The proof model, smart contract, and all previous stages are
unchanged.

```bash
cd python-client
PYTHONPATH=. .venv/bin/uvicorn api.main:app --reload
# Interactive Swagger docs: http://127.0.0.1:8000/docs
```

```bash
# Liveness
curl http://127.0.0.1:8000/health

# Upload a file and get its SHA-256
curl -F "file=@works/sample_work.txt" http://127.0.0.1:8000/files/hash

# Register a file on-chain (multipart form)
curl -F "file=@works/sample_work.txt" -F "title=My Paper" \
     http://127.0.0.1:8000/register/file
```

Endpoint groups: `/health`, `/files`, `/register`, `/verify`, `/evidence`,
`/packages`, `/batches` (20 routes total). Every response carries a `status`
field (`"ok"` / `"error"`).

> ⚠️ **Local development only.** This service can sign on-chain transactions
> using the `.env` private key, read local files, and accept encryption
> passwords. Do **not** expose it to the public internet without authentication,
> rate limiting, input validation, and secure key management.

📄 Full design: [docs/stage10_fastapi_service.md](docs/stage10_fastapi_service.md)

## Smart Contract

[ProofOfExistence.sol](contracts/src/ProofOfExistence.sol) exposes two core methods:

| Method | Type | Description |
|--------|------|-------------|
| `register(bytes32 fileHash, string uri)` | Write | Register a file hash on-chain |
| `verify(bytes32 fileHash)` | Read | Query registration info for a file hash |

### Deploy with Foundry

```bash
cd contracts
cp .env.example .env
# Edit .env

source .env
forge script --broadcast --rpc-url $SEPOLIA_RPC_URL \
  --private-key $SEPOLIA_PRIVATE_KEY \
  script/Deploy.s.sol
```

## Security

Full policy: [SECURITY.md](SECURITY.md)

> **⚠️ Important:** The `.env` files contain sensitive information and are excluded
> from version control via `.gitignore`.

- **Never commit** a real private key (`PRIVATE_KEY`) to Git
- **Never commit** an RPC URL containing an API Key
- Use `.env.example` as a template and create `.env` locally
- Use a dedicated test wallet isolated from your main wallet
- Keep the app on `127.0.0.1`; it has no authentication
- Backups never contain `.env`, keys, or passwords; restore requires
  `--confirm`; all transaction-broadcasting operations require confirmation

## Use Cases

- 🎓 Blockchain technology learning
- 📖 Solidity + Python engineering reference
- 🔐 Proof-of-Existence prototype
- 👨‍🏫 Teaching and demonstration
- 📝 Technical blog companion code

## License

[MIT License](LICENSE) — built as an educational project; see
[MAINTENANCE.md](MAINTENANCE.md) for the support scope.
