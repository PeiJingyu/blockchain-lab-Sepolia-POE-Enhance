# Architecture

## Layered Overview

```
poe-app CLI                 FastAPI service            Web dashboard
    │                            │                          │
    ▼                            ▼                          ▼
Application services  ◄──  api/services.py  ◄──  api/routes_dashboard*.py
    │
    ▼
Evidence core (proof_client/)
  hashing · evidence records · repositories · packages · Merkle ·
  crypto · validation · explanation · reports
    │
    ▼
Network context (network_config + network_context)
  network JSON configs → validated Web3 context per network
    │
    ▼
Blockchain contract (contracts/src/ProofOfExistence.sol)
```

Every surface (CLI, API, dashboard) calls the same evidence core; the HTTP
layer adds no business logic of its own.

## Main Directories

| Path | Contents |
|------|----------|
| `contracts/` | Solidity ProofOfExistence contract (Foundry) |
| `python-client/proof_client/` | Evidence core + all CLIs + app packaging |
| `python-client/api/` | FastAPI routes, services adapter, dashboard routes |
| `python-client/web/` | Jinja2 templates + static assets |
| `python-client/networks/` | Network configuration JSON (data, not code) |
| `docs/` | Stage docs, evidence model, verification standard, blogs |
| `examples/` | Schema-validated example evidence artifacts |
| `scripts/` | Install, test, smoke-test and release scripts |
| `cpp-core/` | C++ blockchain fundamentals (learning material) |

## Data Flow (registration)

1. File → SHA-256 (`hash_file`)
2. Hash + URI → contract `register` via a validated network context
3. Transaction receipt → `EvidenceRecord` (dataclass)
4. Record → JSON (`evidence/`) + SQLite (`evidence.db`)
5. Optional: PDF certificate, evidence package ZIP, IPFS upload

## Evidence Flow

Evidence is **JSON first**. Every artifact (single-file record, Merkle batch,
per-file proof, deployment record, gas study, package manifest) is a
versioned JSON document that validates against Evidence Schema v1.0 and can
be explained by `explain_evidence` and verified per Verification Standard
v1.0 without this codebase.

## Verification Flow

1. Recompute the file hash locally.
2. Validate the evidence JSON structure (`validate_evidence`).
3. Query the contract on the recorded network for that hash.
4. Compare owner / timestamp / URI; for batches, replay the Merkle proof.

## Network Flow

Networks are data: each JSON config carries chain id, RPC env key, explorer
base URL and token symbol. `network_context` validates chain id against the
live RPC before any transaction, so a misconfigured RPC fails closed.

## Security Boundaries

- Local-only HTTP service (127.0.0.1, no auth) — see `SECURITY.md`
- Secrets live only in `.env`; never in records, backups, logs or responses
- Transaction-broadcasting operations require explicit confirmation
- Restore validates archive paths (no zip-slip)

## Design Principles

- Local-first — no cloud dependency for core evidence workflows
- Evidence as JSON — versioned, portable, independently verifiable
- Network config as data — adding a chain is a JSON file, not a code change
- Verification before trust — chain id checks, hash recomputation, schema
  validation
- Backward compatibility — old evidence keeps loading as schemas grow
- No secret leakage — enforced by tests, not just convention
- Explicit proof boundaries — docs state what a record does not prove
