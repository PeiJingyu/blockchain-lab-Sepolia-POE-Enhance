# Installation Verification — v1.0.0 (post-release)

Fresh-clone verification of the **published** v1.0.0 tag, executed
2026-07-04 immediately after the GitHub Release. This validates the
artifact strangers actually download, not the maintainer's working tree.

## Environment

| Item | Value |
|------|-------|
| Source | `git clone --branch v1.0.0 --depth 1` from GitHub |
| Checkout | commit `028cdaf` (v1.0.0) |
| OS | macOS (Darwin 25.5.0, Apple Silicon) |
| Python | 3.14 |
| Install | brand-new virtualenv, isolated `POE_APP_HOME` |

## Steps Executed

```bash
git clone --branch v1.0.0 --depth 1 \
  https://github.com/Jeremy-Pei/blockchain-lab-Sepolia-POE-Enhance.git
cd blockchain-lab-Sepolia-POE-Enhance/python-client
python3 -m venv .venv
./.venv/bin/pip install -e .
export POE_APP_HOME=<fresh dir>
./.venv/bin/poe-app init
./.venv/bin/poe-app version
./.venv/bin/poe-app doctor
```

## Results

- `pip install -e .` completed cleanly; `poe-app` entry point installed.
- `poe-app version`: app **1.0.0**, evidence model 1.0, schema 1.0,
  verification standard 1.0.
- `poe-app doctor`: exit code 0, readiness **READY_FOR_LOCAL_USE**,
  **0 failures**, 4 warnings.

### Expected warnings on a pristine clone

The four warnings mark optional pieces a brand-new user has not set up
yet: no `.env` (so no RPC URL and no contract address) and no compiled
Foundry artifact (`contracts/out/` is build output, not tracked).
`INSTALL.md` covers all of them; none block local evidence workflows
(hashing, validation, examples, mock IPFS).

## Verdict

The published v1.0.0 artifact installs from scratch to
`READY_FOR_LOCAL_USE` with no undocumented steps. Release confirmed.
