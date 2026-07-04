# Security Policy

This project is a **local-first** proof-of-existence evidence system. Its
security model assumes a single trusted user on a trusted machine.

## Local-Only Design

The FastAPI service and web dashboard are designed to run on `127.0.0.1`.
They have **no authentication, no authorization, and no rate limiting**.

Do not bind the dashboard to `0.0.0.0` unless authentication and access
control are added. `poe-app run` warns when bound to a non-loopback address.

## Private Key Handling

- The signing key is read only from the `PRIVATE_KEY` environment variable
  (typically via `.env`).
- This project does not store your private key in evidence records, reports,
  packages, backups, or logs.
- The key is never returned by any API endpoint and never rendered by any
  dashboard template; the settings page shows only a configured/not-configured
  badge.

## Environment Variables

- `.env` is git-ignored and must never be committed.
- `.env.example` documents required variables with placeholder values only.
- API responses and dashboard pages never echo raw environment contents;
  RPC URLs are reported only as configured/not-configured.

## Backup Exclusions

`poe-app backup` archives evidence data only. It deliberately excludes
`.env`, private keys, passwords, `uploads/`, `tmp/` and `api_tmp/`. Restore
requires explicit confirmation and rejects unsafe archive paths (absolute
paths, drive letters, `..` traversal).

## IPFS Privacy

Plain IPFS upload publishes your file content to a public network. Anyone
with the CID can fetch it. Use encrypted IPFS mode for private content.

## Encrypted IPFS Caveats

- Encryption is AES-256-GCM with a PBKDF2-derived key. If you lose the
  password, the content is unrecoverable — the stored salt/nonce are not
  sufficient to decrypt.
- Uploaded ciphertext cannot be reliably deleted from IPFS later.

## Mainnet Disabled by Default

The default configured networks are testnets (Sepolia, Base Sepolia) and a
local Anvil node. No mainnet RPC or contract is configured out of the box.
Operations that broadcast transactions (registration, deployment) require an
explicit confirmation flag.

## Dashboard Exposure Warning

The dashboard can trigger on-chain transactions with your configured key and
can read local evidence files. Treat access to the dashboard as equivalent to
access to your machine account. Keep it on `127.0.0.1`.

## What Evidence Does and Does Not Prove

Evidence records prove hash registration: a specific hash was recorded on a
specific chain at a specific time by a specific address. They do **not**
prove legal authorship, copyright ownership, originality, or absence of
infringement. See `docs/evidence_model_v1.md`.

## Known Residual Risks

- A compromised local machine can read `.env` and all local evidence data.
- A malicious RPC provider can return misleading chain data unless
  cross-checked against independent providers or a block explorer.
- IPFS availability depends on pinning and provider reliability.

## Responsible Disclosure

This is a learning project without a bug bounty. If you find a security
issue, please open a GitHub issue without exploit details, or contact the
repository owner directly, and allow reasonable time for a fix before
publishing details.
