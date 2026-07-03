# Evidence Package Standard v1.0

**Status:** Frozen (Stage 14)
**Builder:** `proof_client/package_exporter.py` ·
`python -m proof_client.export_package`
**Verifier:** `python -m proof_client.verify_package <package.zip>`

An evidence package is the **portable, self-describing unit of evidence**:
everything a third party needs to verify a claim without visiting this
repository or trusting this service.

## 1. Design requirements

1. **Self-contained** — evidence, reports, and verification instructions
   travel together.
2. **Tamper-evident** — `manifest.json` lists the SHA-256 of every file;
   one changed byte anywhere is detectable.
3. **Self-explaining** — the package states its own proof boundary; a
   reader learns what it proves *and what it does not prove* from the
   package alone.
4. **Privacy-aware** — encrypted records exclude the plaintext by default;
   only ciphertext and public parameters are included.

## 2. Directory layout

```
evidence_package_<yyyymmdd>_<hash8>/
├── original/
│   └── <file_name>                    # plaintext work (omitted for
│                                      #   encrypted records — a README
│                                      #   explains why)
├── evidence/
│   └── evidence_<hash8>.json          # machine-readable evidence record
├── reports/
│   ├── proof_report_<hash8>.md        # Markdown certificate
│   └── proof_report_<hash8>.pdf       # PDF certificate (with Proof
│                                      #   Boundary Notice)
├── verification/
│   ├── verification_guide.md          # step-by-step third-party guide
│   ├── verification_commands.txt      # copy-pasteable commands
│   ├── verification_standard_summary.md   # Verification Standard v1.0
│   └── proof_boundary_notice.md       # proves / does-not-prove lists
├── ipfs/                              # only when the record has a CID
│   ├── ipfs_metadata.json
│   └── ipfs_gateway_links.txt
├── encrypted/                         # only for encrypted records
│   ├── encrypted_file.enc             # ciphertext copy (if available)
│   └── encryption_metadata.json       # PUBLIC salt/nonce/KDF — no password
├── manifest.json                      # SHA-256 of every file above
└── README.md                          # contents table + quick verification
```

Batch packages (Stage 9) follow the same principles with
`batch_evidence.json`, `leaves.json`, `merkle_tree.json`, and a
`proofs/` directory holding one `*.proof.json` per file.

## 3. manifest.json

```json
{
  "package_version": "1.0",
  "package_type": "ProofOfExistenceEvidencePackage",
  "evidence_type": "evidence_package",
  "evidence_model_version": "1.0",
  "schema_version": "1.0",
  "verification_standard_version": "1.0",
  "generated_at_utc": "2026-07-03T12:00:00Z",
  "files": [
    {"path": "README.md", "sha256": "…"},
    {"path": "evidence/evidence_2fea3737.json", "sha256": "…"}
  ]
}
```

Rules:

- `files` covers **every** file in the package except `manifest.json`
  itself.
- The manifest is written last (after the README and final PDF), so its
  checksums cover the final state of every file.
- The manifest's own SHA-256 is printed inside the PDF certificate
  ("Package manifest hash"), binding certificate and package together.

## 4. Required standards content (Stage 14)

Every package MUST include, under `verification/`:

- **`proof_boundary_notice.md`** — the Proof Boundary Notice plus the
  per-type proves / does-not-prove lists for the packaged evidence type.
- **`verification_standard_summary.md`** — a condensed Verification
  Standard v1.0: integrity check, schema validation, hash recomputation,
  on-chain confirmation, and the explain command.

The full standards live in the repository
(`docs/evidence_model_v1.md`, `docs/verification_standard_v1.md`, …);
the package carries summaries so it remains lightweight yet
self-explaining.

## 5. Verification of a package

```bash
# 1. Integrity — every file vs manifest.json
python -m proof_client.verify_package evidence_package_20260703_2fea3737.zip

# 2. Schema — the inner evidence record(s)
python -m proof_client.validate_evidence evidence/evidence_2fea3737.json

# 3. Meaning — what this evidence does and does not prove
python -m proof_client.explain_evidence evidence/evidence_2fea3737.json

# 4. The work itself
shasum -a 256 original/<file_name>       # must equal file_hash

# 5. The chain (see verification/verification_guide.md)
```

Programmatic: `verification_standard.verify_package_standard(package_dir)`
runs steps 1–2 and reports per-check results.

## 6. What a package proves

- Every file in it is byte-identical to what the packager assembled
  (manifest checksums).
- The inner evidence records prove whatever their own proof boundaries
  state — nothing more.

A package is a **container with integrity**, not an additional proof of
authorship.
