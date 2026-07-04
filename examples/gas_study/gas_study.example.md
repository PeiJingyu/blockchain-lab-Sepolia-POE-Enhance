# Gas Study — Example Report

**Study ID:** `gas_study_example_0001` (example only — mock transaction data)
**Network:** Ethereum Sepolia (chain id 11155111)
**Gas price used:** 1.5 gwei

| Workflow | Files | Gas Used | Total Fee (ETH) | Cost per File (ETH) |
|----------|------:|---------:|----------------:|--------------------:|
| single_file | 1 | 25,500 | 0.0000382500 | 0.0000382500 |
| ipfs | 1 | 25,800 | 0.0000387000 | 0.0000387000 |
| merkle_batch | 3 | 26,000 | 0.0000390000 | 0.0000130000 |

The Merkle batch amortises one transaction over many files, so per-file cost
falls as the batch grows. See `docs/stage13_deployment_and_gas_study.md` for
the real measured study.
