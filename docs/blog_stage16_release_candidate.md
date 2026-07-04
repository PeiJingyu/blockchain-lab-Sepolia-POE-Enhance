# Preparing a Blockchain Evidence System for v1.0: Stage 16 Release Hardening

*Stage 15 made the system operable. Stage 16 makes it releasable.*

## Why release hardening became necessary

For fifteen stages, this project answered feature questions: how to hash a
file, register it on-chain, prove membership in a Merkle batch, encrypt
before IPFS, standardise the evidence model, package the whole thing as a
local app. By Stage 15 the honest answer to "does it work?" was yes — it
initialises, runs, checks itself, backs itself up.

But "it works" and "it is ready to release" are different claims. Ready
means a stranger can clone it, install it, understand what it does and does
not prove, trust that their private key never leaks, and reproduce every
check I run before tagging. None of that comes from another feature. So
Stage 16 adds no new proof mechanism at all. It is the release: scope
freeze, version discipline, documentation, security review, examples,
smoke tests, and a mechanical release gate.

> A system is not ready because it works once; it is ready when it can be
> installed, tested, explained, backed up, and trusted within clear
> boundaries.

## Freezing the v1.0 scope

The most valuable document in this stage might be the one that lists what
v1.0 will *not* do: no SaaS hosting, no user accounts, no mainnet payment
flow, no legal adjudication, no mobile or desktop apps. Freezing scope
converts an open-ended project into a finishable release. `docs/v1_scope.md`
draws that line, and `ROADMAP.md` gives the excluded ideas a place to live
so cutting them doesn't feel like losing them.

Version strategy follows the same discipline. The app version moves to
0.16.0 with a single source of truth in `version.py`, checked against
pyproject, changelog and README by `scripts/check_versions.py`. The evidence
model, schema and verification standard stay at 1.0 — formats that third
parties verify against should not churn with app releases.

## Documentation as infrastructure

Stage 16 treats documentation like code: structured, reviewed, and tested
for existence by the release script. The README stopped being a lab
notebook and became a user entry point; the stage-by-stage history moved
below the fold. Installation got its own guide with a troubleshooting
table; SECURITY.md states the trust model in plain language — local-only,
no authentication, secrets only in `.env`, and the sentence that matters
most: *evidence records prove hash registration, not copyright ownership.*

## The security review that found something

Walking every secret-exposure path (CLI output, API responses, dashboard
templates, PDF reports, evidence packages, backup zips, logs) mostly
confirmed what earlier stages had built: no known private-key leakage path.

But the review caught one real inconsistency. The deployment endpoint has
required `confirm=true` since Stage 13 — it broadcasts a transaction, it
spends gas, it should never fire by accident. The *registration* endpoints
broadcast transactions too, and required nothing. Stage 16 fixed that:
all three register endpoints now demand explicit confirmation, and the
dashboard's register form gained a confirmation checkbox enforced
server-side. That is what release hardening is for — not new capability,
but consistency of the guarantees you already claim.

## Smoke tests and release checks

The full suite (33 test modules, 1,700+ checks) is the truth, but it is not
the tool you reach for after every small change. Stage 16 adds a layered
gate:

- `scripts/smoke_test.sh` — the critical path in seconds: init, doctor,
  app import, example validation, in a throwaway `POE_APP_HOME`.
- `scripts/run_all_tests.sh` — every suite from Stage 1 to Stage 16, one
  command, fail-fast.
- `scripts/check_release_ready.sh` — the mechanical release gate: required
  docs exist, scripts are executable, no `.env` tracked, no key patterns in
  the tree, versions agree, working tree clean.

If a release step cannot be scripted, it ends up in `RELEASE_CHECKLIST.md`
as an explicit checkbox instead of tribal knowledge.

## Examples and installation verification

Two things make a project believable to a newcomer: an example of every
artifact it claims to produce, and proof that installation works somewhere
other than the author's machine.

`examples/` now holds one schema-validated artifact per evidence type. The
Merkle batch example is deliberately half-real: the root and per-file proofs
are genuinely recomputable from the included files, while the on-chain
fields are clearly mock. You can run the verifier against it and watch the
math check out. And the install path was executed from scratch — fresh
virtualenv, `pip install -e .`, `poe-app init`, `poe-app doctor` — with the
transcript recorded in `docs/install_verification_v0.16.0.md`.

## What this prepares for v1.0

v0.16.0 is the release candidate: same scope as v1.0.0, with the hardening
finished. What remains is to live with the RC briefly, let the checklist
catch anything the hardening missed, and then re-tag the same frozen scope
as v1.0.0.

The core sentence of the whole project now has its final clause:

> The evidence hash proves the file.
> The network context tells where the proof lives.
> The gas record tells what it cost to put it there.
> The evidence model explains what that proof means.
> The local app packaging makes the system operable and preservable.
> The release hardening makes it ready for v1.0.
