# Installation Verification — v0.16.0

Fresh-environment installation of the packaged application, executed on
2026-07-04 as part of the Stage 16 release-candidate preparation.

## Environment

| Item | Value |
|------|-------|
| OS | macOS (Darwin 25.5.0, Apple Silicon) |
| Python | 3.14.5 |
| Git | 2.54.0 |
| Install mode | brand-new virtualenv, isolated `POE_APP_HOME` |

## Steps Executed

```bash
python3 -m venv fresh_venv
./fresh_venv/bin/pip install -e <repo>/python-client

export POE_APP_HOME=<temp dir>
./fresh_venv/bin/poe-app init
./fresh_venv/bin/poe-app version
./fresh_venv/bin/poe-app doctor
```

## Results

- `pip install -e .` completed without errors; the `poe-app` entry point was
  installed into the fresh venv.
- `poe-app init` created the full app-home tree (evidence, packages,
  reports, backups, logs, config) and initialized the SQLite database.
- `poe-app version` reported: app 0.16.0, evidence model 1.0, schema 1.0,
  verification standard 1.0.
- `poe-app doctor` exit code 0, readiness **READY_FOR_LOCAL_USE**,
  0 failures, 2 warnings.

### Known Warnings (expected on a fresh machine)

```
[WARN] RPC URL: SEPOLIA_RPC_URL not configured
[WARN] Contract address: SEPOLIA_CONTRACT_ADDRESS not configured
```

Both mark optional on-chain integrations; local workflows (hashing,
validation, mock IPFS, examples) work without them. Configuring `.env` as
described in `INSTALL.md` clears them.

## Service URLs (after `poe-app run`)

- Dashboard: <http://127.0.0.1:8000/>
- API docs: <http://127.0.0.1:8000/docs>

## Verdict

Installation verified for v0.16.0: a new user reaches a
`READY_FOR_LOCAL_USE` system with `pip install -e .` → `poe-app init` →
`poe-app doctor`, with no undocumented steps.
