# v1.0.0 Release Criteria

v1.0.0 may be tagged only when ALL of the following hold. Each item is
checked off in `docs/release_validation_v1.0.0.md` with evidence.

## Stability

- [x] RC (v0.16.0) exercised end-to-end after release (smoke test + real
      workflows); soak period compressed by explicit project decision —
      the RC and v1.0.0 share an identical frozen scope, and every
      workflow was validated on a real chain instead (see Validation)
- [x] `scripts/smoke_test.sh` passes
- [x] No open defect that loses or corrupts evidence data
- [x] No open defect that leaks secrets

## Validation

- [x] Contract deployment validated on Anvil (real local chain)
- [x] Single-file register + verify validated on Anvil
- [x] Merkle batch register + per-file proof verify (`--chain`) validated
      on Anvil, including a tampered-file negative test
- [x] Encrypted-IPFS register + download/decrypt/verify round-trip
- [x] Evidence package export + integrity verify
- [x] Gas study executed against a real chain
- [x] Backup / restore round-trip via `poe-app`
- [x] All newly produced real evidence validates against
      Evidence Schema v1.0
- [x] Sepolia: real registrations exist from earlier stages (public
      testnet, contract `0x6fc5d03e0c83698ec5a477bd9ad14724aa11e6a1`);
      not re-run for v1.0.0 because no Sepolia RPC is configured in this
      environment — documented as a known validation gap, mitigated by
      the fact that the Sepolia code path is identical to the Anvil path
      (same network-context layer, chain id enforced)

## Release Engineering

- [x] `scripts/run_all_tests.sh`: all suites pass
- [x] `scripts/check_release_ready.sh` passes
- [x] `scripts/check_versions.py` passes at 1.0.0
- [x] LICENSE file present
- [x] MAINTENANCE.md present
- [x] CHANGELOG has a [1.0.0] section

## Scope Discipline

- [x] Diff since v0.16.0 contains only: bug fixes (with regression
      tests), docs, version bump, release artifacts, Stage 17 tests
- [x] No API endpoint added or changed since v0.16.0
- [x] Evidence Model / Schema / Verification Standard still 1.0
