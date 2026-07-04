# Installation Guide

## Requirements

- Python 3.11+ (3.12 recommended)
- Git
- Foundry (only needed for contract compilation / deployment;
  the Python client ships with a prebuilt ABI)
- Optional: an Ethereum RPC provider (Alchemy / Infura / etc.) for Sepolia
- Optional: an IPFS provider (Pinata) — the built-in mock provider works
  without any account

## Installation

```bash
git clone https://github.com/Jeremy-Pei/blockchain-lab-Sepolia-POE-Enhance.git
cd blockchain-lab-Sepolia-POE-Enhance/python-client

python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate

pip install -e .
poe-app init
poe-app doctor
```

`poe-app doctor` grades readiness. `READY_FOR_LOCAL_USE` with warnings is
normal on a fresh install — warnings mark optional integrations (RPC key,
IPFS account) that are not yet configured.

## Environment Variables

Copy the template and fill in what you use:

```bash
cp ../contracts/.env.example .env   # or create .env by hand
```

| Variable | Purpose | Required |
|----------|---------|----------|
| `PRIVATE_KEY` | Signing key for on-chain registration | Only for registering |
| `SEPOLIA_RPC_URL` | Sepolia RPC endpoint | Only for Sepolia |
| `CONTRACT_ADDRESS` | Deployed ProofOfExistence address | Only for on-chain ops |
| `PINATA_JWT` | Pinata IPFS uploads | Optional (mock works) |
| `DEFAULT_NETWORK` | Default network key (`sepolia`, `anvil`, …) | Optional |

Never commit `.env`. See `SECURITY.md`.

## Running the App

```bash
poe-app run
```

Then open <http://127.0.0.1:8000/> (dashboard) and
<http://127.0.0.1:8000/docs> (API docs).

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `PRIVATE_KEY not set` | Add it to `python-client/.env`; only needed for registration/deployment |
| `RPC URL missing` / connection refused | Set `SEPOLIA_RPC_URL`, or use `anvil` network with a local `anvil` node running |
| Chain ID mismatch | Your RPC URL points at a different network than the selected network key |
| Contract address missing | Deploy with `python -m proof_client.deploy_contract --network anvil --confirm` or set `CONTRACT_ADDRESS` |
| PDF generation error | `pip install reportlab` (installed by default with `pip install -e .`) |
| IPFS upload fails | Use the default `mock` provider, or set `PINATA_JWT` |
| Port 8000 already in use | `poe-app run --port 8001` |
| Foundry artifact missing | `cd contracts && forge build` (only needed for deployment) |

Run `poe-app doctor` after any change — it points at the failing item.
