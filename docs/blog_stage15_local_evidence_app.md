# From Developer Project to Local Evidence App: Stage 15 of a Proof-of-Existence System

*Stage 15 of an ongoing blockchain development series*

---

Fourteen stages in, the system had every capability I set out to build and a few I didn't: file hashing, on-chain registration on two testnets, encrypted IPFS storage, Merkle batching, PDF certificates, tamper-evident evidence packages, a REST API, a web dashboard, one-command contract deployment, a gas cost study, and — as of Stage 14 — a versioned evidence model that states precisely what each proof does and does not establish.

What it did not have was an answer to the most mundane question in software:

> "How do I run this?"

The honest answer was embarrassing for a system that claims to preserve evidence for years: clone the repo, create a venv, install thirteen dependencies, know that the entry point is `PYTHONPATH=. .venv/bin/uvicorn api.main:app`, guess which of nine environment variables you're missing, and hope the SQLite file is where the code expects it. Every capability existed; none of it was *operable* by anyone but its author.

Stage 15 fixes that. It adds no new proof capabilities at all. It packages what exists into a local-first application:

```
pip install -e .
poe-app init
poe-app doctor
poe-app run
```

The one-sentence thesis:

> A proof system is only useful if people can preserve and operate it safely.

---

## Part 1: Why packaging became the next feature

There's a pattern in this series: each stage's feature is the previous stage's unstated assumption. Stage 13 automated deployment because Stage 12's multi-network support quietly assumed a deployed contract. Stage 14 wrote the evidence model down because thirteen stages had quietly assumed everyone knew what a hash proves.

Stage 15 exists because everything so far quietly assumed *me* — my shell history, my mental map of the module layout, my memory of which env var goes with which network. Evidence that outlives its author's shell history is the entire point of a proof-of-existence system. So the operational knowledge had to move out of my head and into the system itself.

That reframing matters because it rules things out. Stage 15 is explicitly **not** a SaaS pivot: no user accounts, no cloud database, no Kubernetes, no payment flow. The system stores private keys and triggers blockchain transactions; the safest deployment model for a single-user evidence tool is the one where packets never leave the loopback interface. The product goal is *local-first packaging*: install, check, run, back up — on one machine, owned by one person.

## Part 2: From scripts to poe-app

The new `pyproject.toml` gives the project a name (`poe-evidence-app`), a version (0.15.0), and a console entry point. One CLI now fronts the whole system:

```
poe-app init       create the app home, config file, database
poe-app run        start the FastAPI + dashboard service
poe-app status     what am I looking at?
poe-app doctor     what works, what's missing?
poe-app backup     zip up everything that matters
poe-app restore    bring it back (with an explicit --confirm)
poe-app version    every version field the system carries
```

None of these commands contains new logic. `run` builds a uvicorn config and points it at the same `api.main:app` that Stage 10 created. That's the point: packaging is a thin, testable layer over capabilities that already work — 27 test suites already guaranteed the layer underneath.

## Part 3: A home directory instead of a scatter

Evidence JSON, packages, reports, uploads, gas studies, the SQLite database — by Stage 14 these lived in eight directories that grew organically. Stage 15 defines a standard app home, resolved with a priority rule: the `POE_APP_HOME` environment variable wins (which is also how every test isolates itself), otherwise `~/.poe-app`.

```
.poe-app/
├── backups/   logs/   config/local_config.json
├── evidence/  packages/  reports/  db/  uploads/  tmp/
└── app_state.json
```

`poe-app init` builds the tree, writes a `local_config.json` with the dashboard host/port and all version fields, initialises the database, and — crucially — *tells you what's still missing* instead of failing later:

```
[OK]   App home: ~/.poe-app
[OK]   SQLite database initialized
[WARN] SEPOLIA_RPC_URL is not configured
[WARN] PRIVATE_KEY is not configured
```

## Part 4: The doctor, and admitting degrees of readiness

My favorite part of Stage 15 is a small design decision inside `poe-app doctor`. The obvious health check returns healthy/unhealthy. But this system is *usefully operable at several distinct levels*, and a binary answer would lie in both directions. So the doctor grades readiness:

```
NOT_READY               → something core is broken
READY_FOR_LOCAL_USE     → hash files, browse and validate evidence
READY_FOR_CHAIN_READ    → + RPC URL: verify against the chain
READY_FOR_CHAIN_WRITE   → + private key + contract: register evidence
READY_FOR_DEPLOYMENT    → + Foundry artifact: deploy contracts
```

A user with no RPC configured isn't "unhealthy" — they can hash, validate and explain evidence all day. A user with an RPC but no key can verify everything and register nothing. The doctor names the level, lists the exact env var that unlocks the next one, and never prints a secret value while doing so. By default it makes no network calls; `--check-rpc` opts into probing the RPC endpoint and confirming the chain ID matches the config.

## Part 5: Backup as an evidence-integrity feature

A proof-of-existence system that loses its evidence directory has failed at its only job, cryptography notwithstanding. `poe-app backup` zips evidence JSON, packages, reports, the SQLite database, network configs and the app config — with a manifest recording the backup version, app version and timestamp.

Two decisions matter more than the zipping:

**What's excluded.** `.env`, private keys, passwords, uploads, scratch space. A backup is exactly the artifact people copy to USB sticks and cloud drives; it must be safe to treat carelessly. Losing a private key with a backup would convert a preservation feature into an exfiltration feature.

**How restore refuses to run.** Restore can overwrite live evidence, so it demands explicit confirmation at every surface — `--confirm` on the CLI, `{"confirm": true}` on the API, a checkbox reading *"I understand this may overwrite local evidence data"* on the dashboard. And because restore extracts an archive somebody may have handed you, it validates every member path against traversal attacks (`../../evil`, absolute paths, drive letters) and silently-skips-and-reports anything outside the six known prefixes. Forty-eight of Stage 15's tests are aimed at this one module.

## Part 6: The system dashboard

Four new pages complete the dashboard. `/dashboard/system` shows versions, paths, database status and the full doctor table with its readiness badge. `/dashboard/backup` drives the backup lifecycle. `/dashboard/about` states what the application is and under which versions of the evidence model it operates.

`/dashboard/settings` is deliberately boring: **read-only**. A first version that let the browser edit `.env` would have meant a web form writing private keys — in an app with no authentication. Instead the page shows each network's RPC and contract state as "Configured: yes/no" and points you at the file to edit. The secrets themselves never reach the template context, and a test asserts the real RPC URL and key values appear nowhere in the rendered HTML.

## Part 7: The local-only boundary, stated everywhere

Stage 14 taught me that boundaries only work when they're explicit. Stage 15 applies that lesson to deployment: the dashboard footer, the System page, the Settings page, the About page, the `/system/status` response and the docs all carry the same sentence —

> This application is designed to run on 127.0.0.1 for local evidence management. Do not bind it to 0.0.0.0 or expose it to the public internet without adding authentication and access control.

`poe-app run --host 0.0.0.0` works — it's your machine — but prints a warning before it obliges. An app that can sign transactions with your key and serve your evidence database should not be one accidental flag away from the open internet without at least saying so.

## Part 8: What this enables next

The numbers: seven new test suites, 307 new checks, 1,665 passing checks total across 27 suites. One new CLI, six system API endpoints, four dashboard pages, and zero new proof semantics.

The stack now reads, bottom to top: a hash proves the file; the network context says where the proof lives; the gas record says what it cost; the evidence model says what the proof *means*; and the application packaging makes all of it something a person can install on a laptop, check with one command, and carry forward on a USB stick.

That last property — evidence that survives its author — was always the real requirement. Fourteen stages built the proof machinery. Stage 15 made it a thing you can keep.

---

*The complete implementation is available in the project repository, tagged v0.15.0.*
