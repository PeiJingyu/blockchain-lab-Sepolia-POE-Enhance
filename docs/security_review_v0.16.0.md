# Security and Privacy Review — v0.16.0

Systematic review of secret-exposure paths and safety guards ahead of the
v1.0 release candidate. Each item was checked against the current code and
is enforced by an automated test where noted
(`proof_client/test_stage16_security_review.py`,
`api/test_stage16_api_hardening.py`,
`api/test_stage16_dashboard_hardening.py`).

## Checklist

| # | Check | Result | Enforcement |
|---|-------|--------|-------------|
| 1 | `.env` is git-ignored | PASS | `.gitignore`; release script checks `git ls-files` |
| 2 | `PRIVATE_KEY` is read only in `wallet.py` / `deploy_contract.py`, never printed | PASS | source scan test |
| 3 | `PRIVATE_KEY` never enters an API response | PASS | API hardening tests |
| 4 | `PRIVATE_KEY` never rendered by dashboard templates | PASS | template scan + settings page test |
| 5 | `PRIVATE_KEY` / `.env` never enter a backup zip | PASS | Stage 15 + 16 backup tests |
| 6 | Encryption passwords never enter evidence records, reports or responses | PASS | Stage 10/16 tests (register response, result page) |
| 7 | Backup excludes `.env`, `uploads/`, `tmp/`, `api_tmp/` | PASS | backup hardening tests |
| 8 | Restore refuses without confirmation | PASS | backup hardening tests |
| 9 | Restore blocks zip-slip (`../`, absolute, drive letters) | PASS | backup hardening tests |
| 10 | Dashboard shows local-only warning | PASS | dashboard hardening tests |
| 11 | Registration endpoints require `confirm=true` (new in 0.16.0) | PASS | API hardening tests |
| 12 | Deployment endpoint requires `confirm=true` | PASS | Stage 13 tests |
| 13 | Restore API requires `confirm: true` | PASS | Stage 15 tests |
| 14 | Mainnet not configured by default (testnets + Anvil only) | PASS | network config review |
| 15 | Plain IPFS upload marked public in docs/dashboard | PASS | docs + privacy notice |
| 16 | Encrypted IPFS warns password loss is unrecoverable | PASS | docs + examples privacy notice |
| 17 | Settings page shows only configured/not-configured, no secret values | PASS | dashboard hardening tests |
| 18 | `poe-app run` warns when binding beyond loopback | PASS | Stage 15 CLI code |

## Changes Made During This Review

- `/register/file`, `/register/file/ipfs` and `/register/file/encrypted-ipfs`
  previously broadcast a transaction without confirmation. They now require
  `confirm=true`, and the dashboard register form gained a confirmation
  checkbox, aligning registration with the deployment endpoint.

## Conclusion

No known private-key leakage path was found in CLI, API, dashboard, report,
package, backup, or log outputs.

Known risks remain:

- A compromised local machine can access local files and environment
  variables — outside this project's threat model (see
  `docs/threat_model_v1.md`).
- A malicious RPC provider may return misleading data unless cross-checked.
- IPFS availability depends on pinning and provider reliability.
- Evidence proves hash registration, not legal copyright ownership.
