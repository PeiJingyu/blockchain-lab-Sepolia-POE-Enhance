# v1.0 Scope

**Status: FROZEN — v1.0.0 was released against this scope on 2026-07-04.**

This document freezes the functional boundary for the v1.0 release line.
v0.16.0 was the release-candidate preparation; v1.0.0 shipped this scope
and nothing more.

## What v1.0 Supports

- Single-file proof-of-existence (SHA-256 → on-chain registration)
- IPFS evidence (plaintext upload, CID recorded in evidence)
- Encrypted IPFS evidence (AES-256-GCM, ciphertext-only upload)
- Merkle batch evidence (one transaction, per-file proofs)
- Evidence as versioned JSON (Evidence Schema v1.0)
- SQLite local evidence repository + JSON evidence store
- PDF certificates and portable evidence packages (ZIP + manifest +
  verification guide)
- FastAPI local service with unified error envelope
- Web dashboard (hash, register, verify, browse, packages, batches,
  deployments, gas studies, system, backup, settings, about)
- Multi-network configuration as data (Sepolia, Base Sepolia, Anvil)
- Contract deployment automation with deployment records
- Standardised gas cost studies (JSON / CSV / Markdown / PDF)
- Evidence Model v1.0 and Verification Standard v1.0
- Local app CLI (`poe-app`: init / run / status / doctor / backup /
  restore / version)
- Backup and restore with secret exclusion and zip-slip protection
- System health check with readiness grading

## What v1.0 Does Not Support

- Public SaaS hosting or any multi-tenant deployment
- User account system, login, or role-based access control
- Mainnet commercial payment flow
- Legal copyright adjudication of any kind
- Identity verification beyond wallet address
- Permanent IPFS pinning guarantee
- Smart contract audit guarantee
- Mobile app or Electron desktop app
- Contract upgrade proxies

## Known Limitations

- The HTTP service has no authentication; it is safe only on 127.0.0.1.
- Evidence timestamps come from block timestamps and are only as reliable
  as the underlying chain.
- Testnet registrations can disappear if a testnet is deprecated; the
  evidence JSON survives but on-chain verification would fail.
- IPFS availability depends on the pinning provider; the mock provider is
  local-only.
- The SQLite repository is single-user; no concurrent-writer support.

## Security Boundaries

- Local-only trust model: one user, one machine (see `SECURITY.md`).
- Secrets live exclusively in `.env`; never in evidence, backups, or logs.
- All transaction-broadcasting operations require explicit confirmation.
- Proof boundary: a record proves hash registration, not authorship or
  copyright ownership (see `docs/evidence_model_v1.md`).

## Future Work

Post-v1.0 candidates are tracked in `ROADMAP.md` (external verifier tool,
signed packages, L2 experiments, Docker, optional auth). None of them block
v1.0.0.
