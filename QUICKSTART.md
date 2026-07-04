# Quick Start

The fastest path to a running system. Full details: `INSTALL.md`.

## 1. Install

```bash
cd python-client
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

## 2. Initialize

```bash
poe-app init
```

## 3. Check System

```bash
poe-app doctor
```

`READY_FOR_LOCAL_USE` (warnings are fine) means you can proceed.

## 4. Start Dashboard

```bash
poe-app run
```

Open: <http://127.0.0.1:8000/> — local use only; do not expose publicly.

## 5. First Evidence Workflow

1. **Hash a file** — Dashboard → *Hash*, or:
   `PYTHONPATH=. python -m proof_client.hash_file myfile.txt`
2. **Register it** — Dashboard → *Register* (tick the confirmation checkbox).
   No testnet setup yet? Run a local chain: `anvil`, then deploy with
   `python -m proof_client.deploy_contract --network anvil --confirm`
   and register on the `anvil` network.
3. **Export the evidence package** — Dashboard → *Packages*.
4. **Verify it** — Dashboard → *Verify*, or:
   `PYTHONPATH=. python -m proof_client.verify_file myfile.txt`

Example outputs of every workflow live in `examples/`.
