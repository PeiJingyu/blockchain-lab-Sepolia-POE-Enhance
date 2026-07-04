# Release Checklist

Use this checklist for every tagged release. Automation:
`scripts/check_release_ready.sh` covers the mechanical checks;
`scripts/check_versions.py` covers version consistency;
`scripts/run_all_tests.sh` runs every suite; `scripts/smoke_test.sh`
covers the critical path.

## 1. Version

- [ ] `proof_client/version.py` APP_VERSION updated
- [ ] `pyproject.toml` version updated
- [ ] README version references updated
- [ ] Dashboard About page shows the correct version (renders from version.py)
- [ ] API `/system/version` returns the correct version
- [ ] `CHANGELOG.md` has a section for this version
- [ ] `scripts/check_versions.py` passes

## 2. Tests

- [ ] `scripts/run_all_tests.sh` passes (all unit, API and dashboard suites)
- [ ] `scripts/smoke_test.sh` passes
- [ ] Backup / restore tests pass
- [ ] No test requires live private keys
- [ ] No test requires live mainnet or live RPC access

## 3. Security

- [ ] PRIVATE_KEY never printed by CLI, API, dashboard or logs
- [ ] `.env` excluded from backups
- [ ] Passwords excluded from evidence records, reports and responses
- [ ] Dashboard local-only warning visible
- [ ] Mainnet not configured by default
- [ ] Restore requires confirmation
- [ ] Transaction broadcasting (register, deploy) requires confirmation
- [ ] Dashboard does not expose RPC URLs or private keys
- [ ] `scripts/check_release_ready.sh` secret scan passes

## 4. Documentation

- [ ] README updated
- [ ] INSTALL.md accurate for a fresh machine
- [ ] QUICKSTART.md commands verified
- [ ] SECURITY.md reflects current behaviour
- [ ] ARCHITECTURE.md reflects current structure
- [ ] ROADMAP.md updated
- [ ] Evidence Model docs linked (docs/evidence_model_v1.md)
- [ ] Verification Standard linked (docs/verification_standard_v1.md)
- [ ] examples/ validate via `proof_client.validate_evidence`

## 5. Release

- [ ] `git status` clean
- [ ] Annotated tag created (`git tag -a vX.Y.Z -m "..."`)
- [ ] Tag pushed (`git push origin vX.Y.Z`)
- [ ] GitHub Release created
- [ ] Release notes include test counts
- [ ] Release notes state the security boundary (local-only, no auth)
