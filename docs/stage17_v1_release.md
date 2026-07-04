# Stage 17 — v1.0.0 Official Release and Project Finalization

> Stage 16 made the system releasable. Stage 17 ships the release.

## 1. Why a whole stage for a tag?

Because "tag it" is the smallest part of releasing. Stage 17's actual
work: define what "ready" means before touching anything
(`docs/v1_release_criteria.md`), validate the RC against a **real**
chain rather than mocks, fix what that surfaces, complete the legal and
maintenance paperwork, and prove the released artifact works for a
stranger cloning it cold.

## 2. Scope discipline

The v1.0 scope froze in Stage 16. Stage 17 allowed only: bug fixes with
regression tests, the version bump, documentation, release artifacts,
and release tests. The one behavioural change shipped (explorer URL
fix) is a bug fix found *by* the release validation — exactly the kind
of change the process exists to permit.

## 3. Real-chain release validation

All automated suites mock the chain seam by design. Stage 17 ran every
workflow against a live Anvil node: deploy, single-file register/verify,
Merkle batch with on-chain proof verification (plus a tampered-file
negative test), encrypted-IPFS round-trip, package export/verify, gas
study, backup/restore. Full record with transaction hashes:
`docs/release_validation_v1.0.0.md`.

**It paid off.** Batch evidence registered on Anvil carried a Sepolia
explorer URL — a fallback in `batch_merkle_register.py` and
`merkle_evidence.write_proof_json()` dating to Stage 12 that mocked
tests structurally could not catch. Fixed: a resolved network with no
explorer now yields an empty `explorer_url`, never another network's
link. Regression-tested in the Stage 17 suite.

Sepolia was not re-run (no RPC configured in the release environment);
real Sepolia registrations from earlier stages plus the shared
network-context code path are documented as the mitigation.

## 4. The release paperwork

- **LICENSE** — the README had claimed MIT since the beginning; the
  file now actually exists, so GitHub and downstream users can rely on it.
- **MAINTENANCE.md** — SemVer rules for the 1.x line and the core
  promise: *every 1.x release reads, validates and verifies every piece
  of 1.x evidence*. Schema evolution is add-only.
- **CHANGELOG [1.0.0]**, README finalized, `v1_scope.md` marked FROZEN.

## 5. New release engineering

- `scripts/check_doc_links.py` — zero broken relative links in all
  Markdown, wired into `check_release_ready.sh`.
- `proof_client/test_stage17_v1_release.py` — release metadata locked
  by tests: version 1.0.0 everywhere, LICENSE/MAINTENANCE present with
  required commitments, CHANGELOG section, FROZEN marker, validation
  docs present, explorer-URL regression.

## 6. Demo and retrospective

`docs/demo_walkthrough.md` scripts a 10-minute, fully-offline
demonstration (Anvil + mock IPFS) with a fallback plan.
`docs/project_retrospective_v1.md` closes the loop on 17 stages: what
worked (one theme per stage, evidence as JSON, tests as the gate), what
we'd change (real-chain validation earlier, scope freeze sooner).

## 7. Post-release verification

After tagging, v1.0.0 is cloned back from GitHub into a fresh
environment and installed from scratch (`pip install -e .` → `poe-app
init` → `doctor`), recorded in `docs/install_verification_v1.0.0.md`.
The release is only "done" when the artifact strangers download is the
one that works.

## 8. What Stage 17 leaves behind

A versioned, licensed, real-chain-validated v1.0.0 with a written
compatibility promise — and a ROADMAP for everything it deliberately is
not. The 1.x series now owes its users stability, not surprises.
