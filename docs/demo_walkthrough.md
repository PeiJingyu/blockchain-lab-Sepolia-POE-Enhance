# Demo Walkthrough (10 minutes)

A scripted demonstration of the proof-of-existence evidence system,
suitable for teaching, project defense, or screen recording. Fully
offline-capable: everything runs on a local Anvil chain and the mock
IPFS provider.

## Setup (before the demo starts)

```bash
# Terminal 1 — local chain
anvil

# Terminal 2 — deploy + app
cd python-client && source .venv/bin/activate
export ANVIL_RPC_URL=http://127.0.0.1:8545
export PRIVATE_KEY=0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80  # anvil dev key
PYTHONPATH=. python -m proof_client.deploy_contract --network anvil --confirm
export ANVIL_CONTRACT_ADDRESS=<address printed above>
poe-app run
```

Have a small demo file ready (e.g. `demo.txt` with one sentence), and a
folder with ~5 files for the batch segment.

## Minute 0–2 — The Problem

Show the demo file. Ask: *"How would you prove this file existed today,
in a way nobody — including you — can later forge or backdate?"*
Establish the idea: hash the file, anchor the hash in a blockchain, and
the chain's immutability becomes your timestamp.

## Minute 2–4 — Hash and Register

Dashboard → **Hash**: upload `demo.txt`, show the SHA-256.
Dashboard → **Register**: same file, pick network *Anvil Local*,
**tick the confirmation checkbox** (point out: nothing broadcasts a
transaction in this system without explicit confirmation), submit.
Show the result: transaction hash, block number, gas used.

## Minute 4–6 — Evidence and Certificate

Dashboard → **Evidence**: open the new record. Walk the fields —
file hash, network, chain id, owner address, timestamp.
Click **Explain**: read the plain-language statement of what this
evidence proves *and does not prove* (no copyright, no authorship).
Show the PDF certificate and the exportable evidence package.

## Minute 6–8 — Verify Like a Stranger

Dashboard → **Verify**: upload `demo.txt` again → registered ✅.
Now open the file, change one character, save, verify again → **NOT
registered** ❌. One byte changed the hash. *That failure is the entire
security argument of the system.*

## Minute 8–9 — Merkle Batch: Scale for One Transaction

```bash
PYTHONPATH=. python -m proof_client.batch_merkle_register demo_folder \
    --title "Demo batch" --network anvil
```

Five files, one transaction, one Merkle root on-chain. Verify a single
file with its proof:

```bash
PYTHONPATH=. python -m proof_client.verify_merkle_proof \
    --file demo_folder/file1.txt \
    --proof evidence/batches/<batch_id>/proofs/file1.txt.proof.json --chain
```

Point at the gas study docs: per-file cost falls as the batch grows.

## Minute 9–10 — The Boundary

Close with the two honesty statements:

1. **Proof boundary** — the chain proves *the hash existed at time T
   under address A*. It does not prove you wrote it, own it, or that it
   is original (`docs/evidence_model_v1.md`).
2. **Security boundary** — the app is local-only on 127.0.0.1, with no
   authentication; secrets stay in `.env` and never enter evidence,
   backups, or logs (`SECURITY.md`).

## Fallback Plan

- No network / RPC issues → everything above already runs on Anvil.
- Anvil unavailable → skip on-chain steps; hash, validate
  (`proof_client.validate_evidence`), and explain the shipped examples
  in `examples/` instead — they validate offline.
- Dashboard fails → every step has a CLI equivalent shown above.
