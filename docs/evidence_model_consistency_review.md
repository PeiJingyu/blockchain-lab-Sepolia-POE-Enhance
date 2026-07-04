# Evidence Model Consistency Review

Confirms that the Stage 14 Evidence Model / Verification Standard and the
Stage 15 application packaging remain consistent as of v0.16.0.

## Scope

All evidence-producing and evidence-consuming components: record dataclasses,
validators, explainer, PDF certificates, packages, backups, system status,
and the new `examples/` artifacts.

## Checked Components

| Check | Result |
|-------|--------|
| `EvidenceRecord` carries `schema_version` (default "1.0") | PASS |
| `BatchEvidence` carries `evidence_type` ("merkle_batch") | PASS |
| `DeploymentRecord` carries `evidence_model_version` | PASS |
| `GasStudyRecord` carries `verification_standard_version` | PASS |
| PDF certificate includes the proof-boundary notice | PASS (Stage 14) |
| Evidence package includes a verification guide | PASS (Stage 6/14) |
| `validate_evidence` validates every file in `examples/` | PASS (Stage 16 tests) |
| `explain_evidence` explains every evidence type in `examples/` | PASS |
| Backup manifest records the app version | PASS |
| `/system/status` returns evidence model / schema / standard versions | PASS |
| `version.py` re-exports model versions from `evidence_model.py` (single source) | PASS |

## Legacy Compatibility

- Pre-Stage-14 records without version fields still load: missing fields
  default to "1.0" because the underlying schema is unchanged.
- Pre-Stage-12 records without `network_key` still load ("" default) and
  render on the dashboard.
- Old backups restore into the current layout; unknown archive prefixes are
  skipped, never extracted.

## Known Limitations

- Version fields say what a record claims to be, not that its on-chain
  content is true — on-chain verification remains a separate step.
- `evidence_type` on legacy records is derived at serialisation time from
  storage flags; a hand-edited record could claim a wrong type (validation
  would flag inconsistent fields).

## Conclusion

Evidence Model v1.0, Evidence Schema v1.0 and Verification Standard v1.0 are
consistent across every producing and consuming surface. No changes to the
model are needed before v1.0.0; the versions are frozen for the v1.0 line.
