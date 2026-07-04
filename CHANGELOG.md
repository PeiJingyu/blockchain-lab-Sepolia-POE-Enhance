# Changelog

All notable changes to this project are documented in this file.
The format loosely follows [Keep a Changelog](https://keepachangelog.com/);
versions correspond to project stages.

## [Unreleased]

Post-v1.0 candidates are tracked in `ROADMAP.md`.

## [1.0.0] — Local-First Blockchain Proof-of-Existence Evidence System (Stage 17)

First official release. The feature scope is identical to the v0.16.0
release candidate (frozen in `docs/v1_scope.md`); this release finalizes it.

### Added
- MIT `LICENSE` file
- Maintenance and compatibility policy (`MAINTENANCE.md`) with the 1.x
  evidence compatibility promise
- Release criteria (`docs/v1_release_criteria.md`) and real-chain release
  validation record (`docs/release_validation_v1.0.0.md`) — every workflow
  executed against a live Anvil node, including negative tests
- Demo walkthrough (`docs/demo_walkthrough.md`)
- Project retrospective (`docs/project_retrospective_v1.md`)
- Documentation link checker (`scripts/check_doc_links.py`), wired into
  the release gate
- Stage 17 release tests (`proof_client/test_stage17_v1_release.py`)

### Changed
- Version bumped to 1.0.0 (evidence model / schema / verification
  standard remain 1.0, now frozen for the 1.x series)
- README finalized for v1.0.0 (release-candidate wording removed)
- `docs/v1_scope.md` marked FROZEN

### Fixed
- Batch evidence and per-file Merkle proofs registered on a network
  without a block explorer (e.g. Anvil) no longer carry a Sepolia
  explorer URL; networks without an explorer now yield an empty
  `explorer_url` (found during real-chain release validation)

## [0.16.0] — v1 Release Candidate Preparation (Stage 16)

### Added
- v1.0 scope documentation (`docs/v1_scope.md`)
- Release checklist (`RELEASE_CHECKLIST.md`)
- Security policy (`SECURITY.md`)
- Installation guide (`INSTALL.md`)
- Quick start guide (`QUICKSTART.md`)
- Architecture documentation (`ARCHITECTURE.md`)
- Roadmap (`ROADMAP.md`)
- Example evidence packages (`examples/` — single file, Merkle batch,
  encrypted IPFS, deployment, gas study; all schema-validated, no secrets)
- Full test runner script (`scripts/run_all_tests.sh`)
- Smoke test script (`scripts/smoke_test.sh`)
- Release readiness check script (`scripts/check_release_ready.sh`)
- Version consistency checker (`scripts/check_versions.py`)
- Security review (`docs/security_review_v0.16.0.md`)
- Evidence model consistency review (`docs/evidence_model_consistency_review.md`)
- Install verification record (`docs/install_verification_v0.16.0.md`)
- Stage 16 test suites (release metadata, backup/restore hardening,
  security review, API hardening, dashboard hardening)

### Changed
- Restructured README as the v1.0 user entry point
- Registration endpoints (`/register/file*`) and the dashboard register form
  now require an explicit confirmation before broadcasting a transaction,
  matching the deployment endpoint
- Stage 15 tests now read the app version dynamically instead of
  hard-coding it

### Fixed
- Version reference inconsistencies across pyproject, version module and docs

### Security
- Reviewed secret exposure paths across CLI, API, dashboard, reports,
  packages, backups and logs
- Confirmed `.env` and private keys are excluded from backups
- Confirmed the dashboard does not expose secrets
- Confirmed every transaction-broadcasting operation requires confirmation

## [0.15.0] — Local Evidence Application Packaging (Stage 15)

- `poe-app` CLI (init / run / status / doctor / backup / restore / version)
- App home directory layout, local config, health checks, structured logging
- Backup/restore with secret exclusion and zip-slip protection
- System status API and dashboard system pages

## [0.14.0] — Evidence Model and Verification Standard (Stage 14)

- Evidence Model v1.0, Evidence Schema v1.0, Verification Standard v1.0
- Evidence validator and explainer (CLI + API + dashboard)
- Threat model and trust boundary documentation

## [0.13.0] — Deployment Automation and Gas Cost Study (Stage 13)

- Contract deployment CLI with deployment records and repository
- Standardised gas cost studies with Markdown/PDF/CSV reports

## [0.12.0] — Multi-Network Evidence Support (Stage 12)

- Network configuration as data (Sepolia, Anvil, Base Sepolia)
- Network context resolution and per-network evidence fields

## Earlier stages

- 0.11.0 — Web evidence dashboard (Stage 11)
- 0.10.0 — FastAPI evidence service (Stage 10)
- 0.9.0 — Merkle batch registration (Stage 9)
- 0.8.0 — Encrypted IPFS evidence (Stage 8)
- 0.7.0 — IPFS integration (Stage 7)
- 0.6.0 — Evidence package system (Stage 6)
- 0.5.0 and earlier — contract, client toolkit, evidence records
