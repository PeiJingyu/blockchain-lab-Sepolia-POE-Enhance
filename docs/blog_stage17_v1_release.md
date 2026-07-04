# Shipping v1.0: What It Takes to Actually Finish a Side Project

*Stage 16 made the system releasable. Stage 17 shipped it.*

## Why "done" needed a definition

Seventeen stages ago this project was one Solidity contract and a
Python script that hashed a file. By the sixteenth stage it was a
local-first evidence system with a dashboard, four evidence types,
three networks, and 1,893 passing tests — and still, "is it done?" had
no honest answer, because I had never written down what done meant.

So Stage 17 started not with code but with a criteria document. Before
touching anything, `docs/v1_release_criteria.md` fixed the bar: every
workflow validated on a real chain, no defect that loses data or leaks
secrets, license and maintenance policy in place, and a diff since the
RC containing nothing but fixes, docs, and release artifacts. Once the
bar exists, releasing stops being a feeling and becomes a checklist.

> A release is not the moment the code is done; it is the moment you
> stop owing the code anything and start owing your users the truth
> about it.

## Real chains, real transactions

Here is the uncomfortable fact about my 1,893 tests: every one of them
mocks the blockchain seam. That is the right design for a test suite —
fast, deterministic, free — and it is also a blind spot, because some
bugs live precisely in the seam you mocked.

Stage 17 ran the whole system against a live Anvil node. Deploy the
contract for real. Register a file, verify it. Register a Merkle batch,
verify one file's proof against the on-chain root, then tamper with a
byte and watch verification fail — the failure *is* the feature.
Encrypt, upload, download, decrypt, compare hashes. Export a package,
verify its manifest. Run a gas study. Back up, restore.

And the real chain found a real bug within minutes. Batch evidence
registered on Anvil — a network with no block explorer — proudly
carried a `sepolia.etherscan.io` link. A fallback written in Stage 12
reached for the legacy Sepolia template whenever a network had no
explorer configured. Every mocked test was structurally incapable of
seeing it, because the mock never exercised a real network config end
to end. The fix is three lines and a regression test; the lesson is
bigger: **mocked tests prove your logic, only real runs prove your
system.** The validation record, transaction hashes included, is in
`docs/release_validation_v1.0.0.md`.

## The paperwork that makes software trustworthy

Two files shipped in Stage 17 contain no code and might matter more
than anything that does.

The first is `LICENSE`. The README had said "MIT" for seventeen stages
— but there was no LICENSE file, which means GitHub showed no license
and careful users legally had nothing. Claiming a license and granting
one are different acts; only the file is the grant.

The second is `MAINTENANCE.md`, which makes one promise worth making:
*every piece of evidence produced under Schema v1.0 stays loadable,
validatable and verifiable across the entire 1.x series.* For an
evidence system this is not a nicety — evidence that can be orphaned
by an upgrade is not evidence. Schema changes are add-only; any 1.x
restores any 1.x backup; version 2.0.0 exists only as the number we
would use if that promise ever had to break. There is no plan for it.

## Tagging v1.0.0 — and cloning it back as a stranger

The version moved from 0.16.0 to 1.0.0 in one file, because Stage 16
made `version.py` the single source of truth and made every test read
it dynamically. The bump changed two lines and broke nothing — which
was itself a test of Stage 16's work.

After the tag: clone the repository back from GitHub into a fresh
directory, fresh virtualenv, `pip install -e .`, `poe-app init`,
`poe-app doctor`. The release is not what is on my machine; it is what
a stranger downloads. Only when the stranger's copy reaches
`READY_FOR_LOCAL_USE` does the release count as shipped.

## Retrospective: what seventeen stages taught me

The full retrospective is in `docs/project_retrospective_v1.md`; the
short version:

- **One theme per stage** kept an open-ended hobby project finishable.
  Scope creep died at stage boundaries.
- **Evidence as versioned JSON** meant five stages of new features were
  additive fields, never migrations.
- **Ending every stage green** made the final release boring — the best
  thing a release can be.
- **What I'd change:** real-chain validation from Stage 12 onward, not
  Stage 17; the scope freeze document five stages earlier; and a
  standalone verifier inside v1.0 instead of at the top of the roadmap.

## What v1.0 is — and honestly is not

v1.0.0 is a teaching-grade, local-first, real-chain-validated
proof-of-existence evidence system, complete within a written boundary:
it proves that a hash was registered on a chain at a time by an
address. It does not prove authorship, ownership, or originality, and
it says so — in the model docs, the explainer, the PDF certificate,
the README, and the security policy.

The project's core sentence, finished:

> The evidence hash proves the file.
> The network context tells where the proof lives.
> The gas record tells what it cost to put it there.
> The evidence model explains what that proof means.
> The local app packaging makes the system operable and preservable.
> The release hardening made it ready for v1.0.
> **The v1.0.0 release makes it real — versioned, licensed, validated
> on real chains, and honest about its boundaries.**
