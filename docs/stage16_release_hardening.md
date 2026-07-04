# Stage 16 — v1.0 Release Candidate and Project Hardening

> Stage 15 made the system operable. Stage 16 makes it releasable.

## 1. Why release hardening?

Fifteen stages produced a working local evidence application. What it lacked
was not features but *release discipline*: a frozen scope, consistent
versions, consolidated documentation, verified installation, reviewed
security boundaries, runnable examples, and repeatable release checks.
Stage 16 adds exactly that and deliberately adds **no new proof mechanism**.

## 2. v1.0 scope

`docs/v1_scope.md` freezes what v1.0 includes (all evidence workflows,
local app, multi-network, docs/standards) and excludes (SaaS, accounts,
mainnet payments, legal adjudication, mobile/desktop apps). v0.16.0 is the
release-candidate preparation; v1.0.0 ships that scope unchanged.

## 3. Version strategy

- `APP_VERSION = "0.16.0"` in `proof_client/version.py` — the single source
  of truth, re-exported to CLI, API, dashboard, backups and reports.
- Evidence Model / Schema / Verification Standard stay at **1.0** — the
  formats did not change and are frozen for the v1.0 line.
- `scripts/check_versions.py` verifies pyproject, CHANGELOG, README and
  `version_info()` all agree.
- Stage 15 tests no longer hard-code the version; they read it dynamically.

## 4. Documentation consolidation

New root-level entry points: `CHANGELOG.md`, `RELEASE_CHECKLIST.md`,
`SECURITY.md`, `INSTALL.md`, `QUICKSTART.md`, `ARCHITECTURE.md`,
`ROADMAP.md`. The README was restructured from a stage log into a v1.0 user
entry document; stage history remains below the fold.

## 5. Installation verification

A fresh-machine install (new virtualenv → `pip install -e .` → `poe-app
init` → `poe-app doctor`) was executed and recorded in
`docs/install_verification_v0.16.0.md`.

## 6. Example evidence packages

`examples/` contains one artifact per evidence type — single file, Merkle
batch (with real, recomputable Merkle root and proofs), encrypted IPFS,
deployment record, gas study. Every JSON validates against Evidence Schema
v1.0; all on-chain values are clearly mock; no secrets are included.

## 7. Smoke testing

`scripts/smoke_test.sh` checks the critical path in an isolated
`POE_APP_HOME`: init, version, doctor, FastAPI import with required routes,
and example validation — in seconds rather than the full suite's minutes.

## 8. Security review

`docs/security_review_v0.16.0.md` walks every secret-exposure path. Outcome:
no known private-key leakage path in CLI, API, dashboard, reports, packages,
backups, or logs. One real gap was found and fixed — see §11.

## 9. Evidence model consistency review

`docs/evidence_model_consistency_review.md` confirms the Stage 14 model and
Stage 15 packaging stayed consistent: version fields on every record type,
validators covering the new examples, backups and system status reporting
model versions, and legacy records still loading.

## 10. Backup / restore hardening

`proof_client/test_stage16_backup_restore_hardening.py` extends Stage 15
coverage: manifest contents, `.env`/uploads/tmp exclusion by content scan,
zip-slip variants (`../`, absolute, drive letters, embedded traversal),
restore-into-empty-home, unknown-prefix skipping, and confirmation guards.

## 11. API hardening

The register endpoints broadcast signed transactions but — unlike
deployment — did not require confirmation. Stage 16 fixes this:
`/register/file`, `/register/file/ipfs` and `/register/file/encrypted-ipfs`
now require `confirm=true` (400 with the unified error envelope otherwise).
`api/test_stage16_api_hardening.py` also locks in: unified
`{status, message}` error envelope, no secret exposure in responses, and
`/docs` availability.

## 12. Dashboard hardening

The register form gained a confirmation checkbox (server-side enforced).
`api/test_stage16_dashboard_hardening.py` verifies every page returns 200,
navigation links resolve, the local-only notice and version are visible,
the settings page shows no secret values, and error pages carry no
tracebacks.

## 13. Release checklist

`RELEASE_CHECKLIST.md` + `scripts/check_release_ready.sh` make the release
gate mechanical: docs exist, scripts executable, no `.env` tracked, no key
patterns in the repo, versions consistent, tree clean.

## 14. Known limitations

Unchanged from `docs/v1_scope.md`: no auth (local-only), block-timestamp
granularity, testnet impermanence, pinning-dependent IPFS availability,
single-user SQLite.

## 15. Next step toward v1.0.0

Run the release checklist against v0.16.0, live with it briefly, fix
anything the RC surfaces, then re-tag the same scope as **v1.0.0 —
Local-First Blockchain Proof-of-Existence Evidence System**.
