# Roadmap

## v1.0.0 (released)

- Local-first blockchain proof-of-existence evidence system
- Evidence Model v1.0 / Evidence Schema v1.0 / Verification Standard v1.0
- Single-file, IPFS, encrypted-IPFS and Merkle-batch evidence
- PDF certificates and portable evidence packages
- Multi-network support (Sepolia, Base Sepolia, Anvil) as data
- Deployment automation and gas cost studies
- Local app packaging (`poe-app`), backup/restore, health checks
- v0.16.0 was the release-candidate preparation; **v1.0.0 shipped this
  frozen scope** (see `docs/release_validation_v1.0.0.md`)

## Post-v1.0 Ideas

Not commitments — candidate directions, roughly ordered by likely value:

- **External verifier tool** — a minimal standalone script that verifies an
  evidence package with no dependency on this repository
- **Signed evidence packages** — sign package manifests so tampering with an
  exported package is detectable offline
- **Mainnet / L2 deployment experiments** — cost and finality studies on
  Base or another L2, still without a payment product
- **Docker packaging** — one-command containerised run
- **Optional authentication layer** — minimal auth so the dashboard can be
  used beyond loopback in trusted networks
- **Better evidence search** — full-text and field queries over the local
  repository
- **Legal evidence report templates** — jurisdiction-aware report wording
- **Desktop packaging** — only if there is real demand beyond `poe-app run`
