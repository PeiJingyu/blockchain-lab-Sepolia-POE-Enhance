# Deployment Record Example

`deployment_record.example.json` is the standardised record written by the
Stage 13 deployment automation (`python -m proof_client.deploy_contract`).

It captures where a ProofOfExistence contract lives and what deploying it
cost: network, chain id, contract address, deployer, transaction, block,
gas and fee — plus the Evidence Model v1.0 version fields so third parties
can validate it like any other evidence artifact.

All on-chain values here are mock. A real record is produced automatically
on every deployment and stored in the deployment repository (SQLite) and
as JSON.

Validate it:

```bash
cd python-client
PYTHONPATH=. python -m proof_client.validate_evidence ../examples/deployment/deployment_record.example.json
```
