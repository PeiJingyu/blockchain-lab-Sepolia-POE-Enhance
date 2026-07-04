# Project Retrospective — v1.0.0

Written at the v1.0.0 release, looking back over seventeen stages.

## The Journey: 17 Stages

| Stage | Theme | Key deliverable |
|-------|-------|-----------------|
| 1–5 | Contract & client foundations | ProofOfExistence.sol, `proof_client` toolkit, evidence records, SQLite repository |
| 6 | Evidence packages | PDF certificate, ZIP package, manifest, verification guide |
| 7 | IPFS | Off-chain copies: CID in evidence, mock + Pinata providers |
| 8 | Encrypted IPFS | AES-256-GCM encrypt-then-upload; plaintext hash stays on-chain |
| 9 | Merkle batches | One transaction for N files, per-file proofs |
| 10 | API | FastAPI service, unified error envelope |
| 11 | Dashboard | Jinja2 web UI over the same services |
| 12 | Multi-network | Network config as data: Sepolia, Base Sepolia, Anvil |
| 13 | Deployment & gas | Deployment automation with records; standardised gas studies |
| 14 | Evidence model | Evidence Model / Schema / Verification Standard v1.0; validator & explainer |
| 15 | Local application | `poe-app` CLI, app home, doctor, backup/restore |
| 16 | Release hardening | Scope freeze, docs, security review, examples, 1893 tests, v0.16.0 RC |
| 17 | Official release | Real-chain validation, LICENSE, maintenance policy, **v1.0.0** |

## By the Numbers

- **1,900+** automated checks across **34** test suites, one command
- **8** evidence artifact types, all versioned JSON under Schema v1.0
- **3** networks supported out of the box (2 testnets + local Anvil)
- **17** stages, each with its own design doc; **7** English blog posts
- **0** known paths that leak a private key into any output

## What Worked

- **One theme per stage.** Every stage answered a single question and
  ended with a tag. Scope never bled between stages.
- **Evidence as JSON.** Making every artifact a versioned, validatable
  document meant each new feature (networks, gas, model versions) was
  an additive field, never a rewrite.
- **Tests as the release gate.** The habit of ending every stage with
  "all suites pass" made Stage 16's hardening a consolidation, not a
  rescue mission.
- **Writing the boundaries down.** "Proves hash registration, not
  copyright" appears in the model docs, the explainer, the PDF, the
  README, and SECURITY.md. Honesty scaled better than features.
- **Real-chain validation last.** The mocked suites caught logic bugs;
  the final Anvil run still caught a real one (wrong explorer URL on
  explorer-less networks) that mocks structurally could not see.

## What We Would Do Differently

- **Validate on a real chain earlier and continuously**, not only at
  release. The Stage 17 find was cheap to fix but had been latent since
  Stage 12.
- **Freeze the scope sooner.** The v1_scope document (Stage 16) would
  have been useful at Stage 10 — several "maybe later" debates would
  have been one-line ROADMAP entries instead.
- **Dynamic versions from day one.** Hard-coded version strings in
  tests caused avoidable churn at every bump until Stage 16 removed
  them.
- **A standalone verifier should have shipped inside v1.0.** Third
  parties currently need this repo to verify a package comfortably;
  it is the top post-v1.0 item for a reason.

## What v1.0 Actually Is

An honest classification: a **teaching-grade, local-first evidence
system** — complete within its stated boundary, validated on real
chains, safe about secrets, explicit about what its proofs mean. It is
not a product, not a legal service, and not audited. That is what the
scope document says, and the release matches the document.

## Where It Goes Next

Tracked in `ROADMAP.md`: external verifier tool, signed evidence
packages, L2 cost experiments, Docker packaging, optional auth. None of
them change the 1.x evidence compatibility promise in `MAINTENANCE.md`.
