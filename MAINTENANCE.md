# Maintenance and Compatibility Policy

This policy takes effect with v1.0.0 and applies to the whole 1.x series.

## Versioning

The project follows Semantic Versioning (MAJOR.MINOR.PATCH):

- **1.0.x** — bug fixes and documentation only; behaviour unchanged.
- **1.x.0** — may add functionality; never breaks reading, validating or
  verifying existing evidence.
- **2.0.0** — reserved for the day the Evidence Model / Schema needs an
  incompatible change. There is no such plan.

The application version lives in `proof_client/version.py`
(`APP_VERSION`) and is checked for consistency by
`scripts/check_versions.py`.

## Evidence Compatibility Promise

This is the core commitment of the 1.x series:

- Every evidence JSON produced under Evidence Schema v1.0 (single-file,
  IPFS, encrypted-IPFS, Merkle batch, per-file proof, deployment record,
  gas study, package manifest) will remain **loadable, validatable,
  explainable and verifiable** by every 1.x release.
- Schema evolution within 1.x only **adds** optional fields; it never
  removes fields or changes the meaning of existing ones.
- Any 1.x release can restore a backup created by any other 1.x release.
- The Verification Standard v1.0 procedure (recompute hash → validate
  structure → query chain → compare) stays valid for all 1.x evidence.

## Support Scope

- This is an educational / learning project maintained on a
  best-effort basis. There is no SLA.
- Security issues take priority — see `SECURITY.md` for the disclosure
  process and the trust model (local-only, no authentication).
- Bugs and questions: GitHub Issues on the repository.

## Dependency Policy

- Dependency versions are only raised for security fixes or hard
  incompatibilities, and always within a MINOR release at most.
- Python 3.11+ remains the supported floor for the 1.x series.

## Deprecation Policy

- Nothing is removed silently. A deprecation is announced in
  `CHANGELOG.md` and the relevant docs at least one MINOR release before
  removal, with a stated migration path.
