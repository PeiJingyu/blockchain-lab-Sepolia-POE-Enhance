# Stage 15 — Local Evidence Application Packaging

Stage 15 packages the proof-of-existence system into a **local-first
evidence application**: installable, runnable, checkable, backupable.

> Stage 14 standardized the evidence model.
> Stage 15 packages the system into a usable local application.

Version: **v0.15.0 — Proof-of-Existence Local Evidence App**

---

## 1. Why package the system?

After fourteen stages the system can hash, register, encrypt, batch,
verify, explain and export evidence — but running it required knowing
the module layout and a long `PYTHONPATH=. uvicorn ...` incantation.
The open questions were operational, not cryptographic:

- How does someone install it?
- How do they know what is configured and what is missing?
- How do they start it?
- How do they back up the evidence they have accumulated?
- How do they restore it on a new machine?

Stage 15 answers these with a unified `poe-app` CLI, a standard app
home directory, an initialization workflow, a doctor, backup/restore,
a system API and dashboard system pages. No new proof capabilities are
added.

## 2. Local-first application boundary

This is **not** a SaaS deployment stage. There is no login, no cloud
database, no public exposure. The application is designed to run on
`127.0.0.1` only:

> **Local-only Notice:** This application is designed to run on
> 127.0.0.1 for local evidence management. Do not bind it to 0.0.0.0
> or expose it to the public internet without adding authentication
> and access control.

The notice appears on the dashboard footer, the System page, the
Settings page, the About page and in this documentation, because the
dashboard can trigger on-chain transactions and read local evidence.

## 3. App home directory

`proof_client/app_paths.py` resolves the app home:

1. `POE_APP_HOME` environment variable (highest priority; also how
   tests isolate themselves)
2. `~/.poe-app` (macOS / Linux; `%USERPROFILE%\.poe-app` on Windows)

Standard layout created by `poe-app init`:

```
.poe-app/
├── evidence/    packages/    reports/    uploads/    tmp/
├── backups/     ← backup zips land here
├── logs/        ← app.log, api.log, error.log
├── db/
├── config/
│   └── local_config.json
└── app_state.json
```

The evidence data itself continues to live in the project data
directories (`python-client/evidence/`, `packages/`, `reports/`,
`evidence.db`) — the app home is the packaging layer on top: config,
logs, backups.

## 4. CLI commands

Installed via the `pyproject.toml` entry point (`pip install -e .`):

```
poe-app init       initialise app home, config file, database
poe-app run        start FastAPI + dashboard (default 127.0.0.1:8000)
poe-app status     show version, paths, quick state
poe-app doctor     full health check with readiness grading
poe-app backup     create a backup zip of evidence data
poe-app restore    restore from a backup zip (requires --confirm)
poe-app version    show all version fields (--json for machines)
```

Without installation:

```
cd python-client
PYTHONPATH=. .venv/bin/python -m proof_client.app run
```

## 5. Initialization workflow

`poe-app init` (`proof_client/app_config.py`) creates the directory
tree, writes `local_config.json` if missing, initialises the SQLite
database, and reports `[OK]` / `[WARN]` per step — warning when `.env`,
the RPC URL, the contract address or `PRIVATE_KEY` are missing.
Re-running init never overwrites an existing config file.

`local_config.json`:

```json
{
  "app_version": "0.15.0",
  "default_network": "sepolia",
  "dashboard_host": "127.0.0.1",
  "dashboard_port": 8000,
  "auto_open_browser": false,
  "app_home": "~/.poe-app",
  "evidence_model_version": "1.0",
  "schema_version": "1.0",
  "verification_standard_version": "1.0"
}
```

## 6. Health check / doctor

`poe-app doctor` (`proof_client/app_health.py`) checks: Python version,
required packages, app home, SQLite access, networks directory, default
network validity, RPC / contract configuration, private key & wallet
derivability, IPFS configuration, PDF generation, Foundry artifact,
FastAPI importability and evidence-model docs. With `--check-rpc` it
also probes RPC reachability and chain-id agreement (network traffic —
off by default).

Readiness is graded on five levels:

| Level | Meaning |
|---|---|
| `NOT_READY` | core pieces missing or failing |
| `READY_FOR_LOCAL_USE` | hash, browse, validate, explain |
| `READY_FOR_CHAIN_READ` | + RPC URL → verify against chain |
| `READY_FOR_CHAIN_WRITE` | + private key + contract → register |
| `READY_FOR_DEPLOYMENT` | + Foundry artifact → deploy contracts |

`doctor` exits non-zero only for `NOT_READY`. Check details never
contain secret values — only "configured / not configured".

## 7. Backup and restore

`proof_client/backup_restore.py` archives what must survive a machine
change: `evidence/`, `packages/`, `reports/`, `db/evidence.db`,
`networks/`, `config/local_config.json`, plus a `backup_manifest.json`
recording backup version, app version, timestamp and exclusions.

**Never archived:** `.env`, `PRIVATE_KEY`, passwords, `uploads/`,
`tmp/`, `api_tmp/`.

Restore safety:

- refuses to run without `--confirm` (CLI), `{"confirm": true}` (API)
  or the confirmation checkbox (dashboard);
- rejects unsafe archive members (absolute paths, drive letters,
  `..` traversal) before extracting anything;
- extracts only known top-level prefixes — unknown entries are
  reported as skipped, never written.

## 8. System API

`api/routes_system.py`:

```
GET  /system/status                     app state summary
GET  /system/version                    unified version fields
GET  /system/paths                      resolved app + data paths
GET  /system/doctor                     health report (?check_rpc=true)
GET  /system/backups                    list backup archives
GET  /system/backups/{name}/download    download a backup zip
POST /system/backup                     create a backup
POST /system/restore                    restore (requires confirm=true)
```

`/system/restore` returns 400 unless the body carries
`{"backup_name": "...", "confirm": true}`; backup names are validated
against path traversal before any filesystem access.

## 9. Dashboard system pages

`api/routes_dashboard_system.py` + four templates:

- `/dashboard/system` — versions, app home, SQLite status, available
  networks, readiness badge, full health-check table.
- `/dashboard/settings` — **read-only** configuration view. Secrets are
  shown only as "Configured: yes/no"; RPC URLs and keys are never
  rendered.
- `/dashboard/backup` — create, list, download and restore backups;
  restore requires the checkbox *"I understand this may overwrite local
  evidence data."*
- `/dashboard/about` — project, versions, GitHub, license, local-only
  security notice.

## 10. Logging

`proof_client/app_logging.py` writes rotating logs to
`<app home>/logs/`: `app.log` (lifecycle), `api.log` (service),
`error.log` (warnings and above). Logged: app start/stop, backup
created, restore completed, doctor warnings. Never logged: private
keys, passwords, raw file contents, RPC URLs.

## 11. Versioning

`proof_client/version.py` is the single source of truth:

```python
APP_VERSION = "0.15.0"
APP_NAME = "Proof-of-Existence Local Evidence App"
# evidence model / schema / verification standard versions are
# re-exported from proof_client.evidence_model (Stage 14)
```

CLI, `/system/version`, the dashboard System and About pages and the
backup manifest all read from this module. (The Stage 10 `/version`
endpoint intentionally keeps reporting its own API version `0.10.0`
for backward compatibility.)

## 12. Packaging and scripts

`python-client/pyproject.toml` defines the `poe-evidence-app` package
with the `poe-app` console entry point:

```
cd python-client
pip install -e .
poe-app init && poe-app doctor && poe-app run
```

Repo-level helper scripts:

- `scripts/install_dev.sh` — venv + editable install + init
- `scripts/run_app.sh` — start the app
- `scripts/check_app.sh` — run doctor

## 13. Testing strategy

Seven new suites, 307 checks, all offline:

| Suite | Checks |
|---|---|
| `proof_client.test_stage15_app_paths` | 40 |
| `proof_client.test_stage15_app_config` | 29 |
| `proof_client.test_stage15_app_health` | 36 |
| `proof_client.test_stage15_backup_restore` | 48 |
| `proof_client.test_stage15_app_cli` | 51 |
| `api.test_stage15_system_api` | 56 |
| `api.test_stage15_dashboard_system` | 47 |

Notable cases: `POE_APP_HOME` override, readiness grading across
configuration states, backups excluding `.env`, restore rejecting
traversal zips, restore confirmation guards at all three surfaces
(CLI / API / dashboard), and secret-leak sweeps over every system
response.

## 14. Limitations

- Single-user, local-only: no authentication, authorization or CSRF
  protection — the reason for the hard local-only boundary.
- Settings page is read-only; `.env` editing stays manual by design.
- Backup covers the project data directories; it does not snapshot
  `.env` (deliberate) so a restored machine still needs its secrets
  re-entered.
- No Docker/Electron packaging yet; candidates for a later stage.
