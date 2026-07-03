# Trust Boundary v1.0

**Status:** Frozen (Stage 14)
**Companion:** [Threat Model v1.0](threat_model_v1.md) ·
[Verification Standard v1.0](verification_standard_v1.md)

A verification result is only as strong as the components it trusts.
This document classifies every component of the system into **trusted**,
**semi-trusted**, and **untrusted**, and states what that trust buys.

## 1. Trusted

Components whose failure breaks the evidence model itself. They are
trusted because they are either mathematics, consensus-protected, or under
the user's exclusive control.

| Component | Why it must be trusted | Failure impact |
|---|---|---|
| SHA-256 (local hashing) | The entire model rests on collision resistance | All hash equality claims collapse |
| The user's private-key custody | The key defines the on-chain "owner" identity | Attacker can register as the user |
| Ethereum / Base chain consensus | Provides the immutable timestamped registry | Registrations could be rewritten |
| Contract bytecode at the recorded address | Stores and answers `verify(hash)` | False positives/negatives on registration |
| The user's local copy of the evidence package | The reference bytes the user verifies against | User verifies the wrong artifacts |

## 2. Semi-trusted

Convenient but replaceable intermediaries. The standard treats their
answers as *claims to cross-check*, not facts. Every semi-trusted
component has an independent path around it.

| Component | Role | Cross-check path |
|---|---|---|
| RPC provider | Reports chain state | Query multiple providers, or run your own node |
| Block explorer | Human-readable receipts | Compare against direct RPC results |
| IPFS gateway | Serves content for a CID | Content is content-addressed: re-hash whatever is served; use several gateways |
| Local SQLite database | Query cache of evidence | Ground truth is the evidence JSON + the chain, not the DB |
| Dashboard / FastAPI service | Convenience UI over proof_client | Every operation has a CLI equivalent; the service adds no authority |
| PDF / Markdown certificates | Human-readable rendering | Derived documents; the JSON + chain are authoritative |

## 3. Untrusted

Inputs the system must assume may be malicious or wrong.

| Component | Assumption | Handling |
|---|---|---|
| User-supplied files | Arbitrary bytes, possibly others' works | Hashing proves existence, never authorship (Proof Boundary Notice) |
| Downloaded evidence packages | Possibly modified in transit | `verify_package` checksums; certificate↔manifest binding; final say is on-chain |
| Third-party JSON evidence | Possibly fabricated | Schema validation + on-chain confirmation required before belief |
| Any unauthenticated network exposure of the dashboard | Hostile internet | Explicitly out of scope: the service is local-development only |
| Encryption passwords chosen by users | Possibly weak | KDF slows attacks; strength is not verifiable by the system |

## 4. Boundary diagram

```
┌─────────────────────────── UNTRUSTED ────────────────────────────┐
│  user files · downloaded packages · third-party JSON · internet  │
└───────────────┬──────────────────────────────────────────────────┘
                │ validate (schema) · checksum (manifest) · re-hash
┌───────────────▼────────────── SEMI-TRUSTED ──────────────────────┐
│  RPC providers · explorers · IPFS gateways · SQLite · dashboard  │
└───────────────┬──────────────────────────────────────────────────┘
                │ cross-check ≥2 sources · content-addressing
┌───────────────▼──────────────── TRUSTED ─────────────────────────┐
│  SHA-256 · chain consensus · contract bytecode ·                 │
│  private-key custody · local package copy                        │
└──────────────────────────────────────────────────────────────────┘
```

## 5. Design consequences

1. **Verification never requires this software.** Any party with a
   SHA-256 tool and chain access can execute the standard by hand — the
   tooling is convenience, not authority.
2. **Every semi-trusted answer is cross-checkable**, and the Verification
   Standard says when to cross-check.
3. **The database is a cache.** Rebuilding it from evidence JSON must
   always be possible; no proof depends on a SQLite row.
4. **The dashboard adds zero trust.** It is documented as
   local-development software precisely so that no one mistakes its
   output for an authenticated verification service.
