"""
verification_standard.py — Verification Standard v1.0 (Stage 14)

Programmatic implementation of the third-party verification procedures
documented in docs/verification_standard_v1.md. Each function runs a fixed
sequence of named checks and returns a structured report:

  {
    "standard": "Verification Standard v1.0",
    "evidence_type": "...",
    "status": "passed" | "failed",
    "checks": [{"name": ..., "passed": ..., "details": ...}, ...],
    "what_is_proven": [...],       # only when status == "passed"
    "what_is_not_proven": [...],
  }

All checks here are OFFLINE and deterministic: hashing, schema validation,
Merkle recomputation, manifest checksums. On-chain confirmation is a
separate, explicitly network-dependent step covered by the existing tools
(verify_file, verify_merkle_proof --chain), because a verification standard
must distinguish what can be proven locally from what requires trusting an
RPC endpoint.
"""

import json
from pathlib import Path

from proof_client.evidence_model import (
    EVIDENCE_TYPE_DEPLOYMENT,
    EVIDENCE_TYPE_ENCRYPTED_IPFS,
    EVIDENCE_TYPE_IPFS,
    EVIDENCE_TYPE_MERKLE_PROOF,
    EVIDENCE_TYPE_PACKAGE,
    EVIDENCE_TYPE_SINGLE_FILE,
    VERIFICATION_STANDARD_NAME,
    proof_boundary,
)
from proof_client.evidence_validator import (
    validate_any,
    validate_deployment_record,
    validate_merkle_proof,
)
from proof_client.hash_file import sha256_hash


# ── Report helpers ────────────────────────────────────────────────


class _Report:
    """Accumulates named checks and renders the final report dict."""

    def __init__(self, evidence_type: str):
        self.evidence_type = evidence_type
        self.checks: list[dict] = []

    def add(self, name: str, passed: bool, details: str) -> bool:
        self.checks.append({"name": name, "passed": passed, "details": details})
        return passed

    def result(self) -> dict:
        passed = all(c["passed"] for c in self.checks) and bool(self.checks)
        boundary = proof_boundary(self.evidence_type)
        return {
            "standard": VERIFICATION_STANDARD_NAME,
            "evidence_type": self.evidence_type,
            "status": "passed" if passed else "failed",
            "checks": self.checks,
            "what_is_proven": boundary["proves"] if passed else [],
            "what_is_not_proven": boundary["does_not_prove"],
        }


def _load_json(report: _Report, path: Path, label: str) -> dict | None:
    """Load a JSON file into a dict, recording a check either way."""
    if not Path(path).exists():
        report.add(f"{label}_exists", False, f"File not found: {path}")
        return None
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        report.add(f"{label}_is_json", False, f"Not valid JSON: {exc}")
        return None
    report.add(f"{label}_loaded", True, f"Loaded {path}")
    return data


def _check_schema(report: _Report, data: dict, validator=validate_any) -> dict:
    """Run schema validation as a named check; returns the validation dict."""
    validation = validator(data)
    report.add(
        "schema_valid",
        validation["status"] == "valid",
        (
            f"Evidence conforms to Evidence Schema v{validation['schema_version']}"
            if validation["status"] == "valid"
            else "; ".join(validation["errors"])
        ),
    )
    return validation


def _check_file_hash(report: _Report, file_path: Path, expected: str) -> str:
    """Recompute a file's SHA-256 and compare with the expected hash."""
    file_path = Path(file_path)
    if not file_path.exists():
        report.add("file_exists", False, f"File not found: {file_path}")
        return ""
    report.add("file_exists", True, f"Found {file_path}")
    computed = sha256_hash(file_path)
    matches = computed.lower() == str(expected).lower()
    report.add(
        "file_hash_matches",
        matches,
        (
            "Computed SHA-256 equals evidence file_hash"
            if matches
            else f"Computed {computed}, evidence has {expected}"
        ),
    )
    return computed


# ── 1. Single-file evidence ───────────────────────────────────────


def verify_single_file_standard(file_path, evidence_path) -> dict:
    """Verify a single-file evidence record against the original file."""
    report = _Report(EVIDENCE_TYPE_SINGLE_FILE)
    evidence = _load_json(report, Path(evidence_path), "evidence")
    if evidence is None:
        return report.result()

    report.evidence_type = validate_any(evidence).get(
        "evidence_type"
    ) or EVIDENCE_TYPE_SINGLE_FILE
    _check_schema(report, evidence)
    _check_file_hash(report, Path(file_path), evidence.get("file_hash", ""))

    tx = evidence.get("tx_hash", "")
    report.add(
        "onchain_reference_present",
        bool(tx),
        (
            "Evidence carries a transaction hash for on-chain confirmation "
            "(run: python -m proof_client.verify_file to query the chain)"
            if tx
            else "Evidence has no transaction hash; on-chain confirmation "
            "is not possible"
        ),
    )
    return report.result()


# ── 2. IPFS evidence ──────────────────────────────────────────────


def verify_ipfs_standard(file_path, evidence_path) -> dict:
    """Verify an IPFS evidence record: file hash + CID metadata consistency."""
    report = _Report(EVIDENCE_TYPE_IPFS)
    evidence = _load_json(report, Path(evidence_path), "evidence")
    if evidence is None:
        return report.result()

    _check_schema(report, evidence)
    _check_file_hash(report, Path(file_path), evidence.get("file_hash", ""))

    cid = evidence.get("ipfs_cid", "")
    report.add(
        "ipfs_cid_present",
        bool(cid),
        f"IPFS CID: {cid}" if cid else "Evidence carries no IPFS CID",
    )
    if cid:
        uri = evidence.get("ipfs_uri", "")
        consistent = uri == f"ipfs://{cid}" or not uri
        report.add(
            "ipfs_uri_consistent",
            consistent,
            (
                "ipfs_uri matches the CID"
                if consistent
                else f"ipfs_uri {uri!r} does not match CID {cid!r}"
            ),
        )
        sha = evidence.get("ipfs_sha256", "")
        if sha:
            matches = sha.lower() == evidence.get("file_hash", "").lower()
            report.add(
                "ipfs_content_hash_matches",
                matches,
                (
                    "Recorded IPFS content SHA-256 equals file_hash"
                    if matches
                    else "ipfs_sha256 differs from file_hash — the uploaded "
                    "content is not the registered file"
                ),
            )
    return report.result()


# ── 3. Encrypted IPFS evidence ────────────────────────────────────


def verify_encrypted_ipfs_standard(
    original_file_path,
    encrypted_file_path,
    evidence_path,
) -> dict:
    """Verify plaintext and ciphertext hashes of an encrypted-IPFS record."""
    report = _Report(EVIDENCE_TYPE_ENCRYPTED_IPFS)
    evidence = _load_json(report, Path(evidence_path), "evidence")
    if evidence is None:
        return report.result()

    _check_schema(report, evidence)
    report.add(
        "record_is_encrypted",
        bool(evidence.get("is_encrypted")),
        (
            "Record is marked as encrypted"
            if evidence.get("is_encrypted")
            else "Record is not marked as encrypted"
        ),
    )

    # Plaintext hash (the on-chain anchor).
    _check_file_hash(report, Path(original_file_path), evidence.get("file_hash", ""))

    # Ciphertext hash (identifies the IPFS blob).
    enc_path = Path(encrypted_file_path)
    expected_enc = evidence.get("encrypted_file_hash", "")
    if not enc_path.exists():
        report.add(
            "encrypted_file_exists", False, f"File not found: {enc_path}"
        )
    else:
        report.add("encrypted_file_exists", True, f"Found {enc_path}")
        computed = sha256_hash(enc_path)
        matches = computed.lower() == str(expected_enc).lower()
        report.add(
            "encrypted_file_hash_matches",
            matches,
            (
                "Computed ciphertext SHA-256 equals encrypted_file_hash"
                if matches
                else f"Computed {computed}, evidence has {expected_enc}"
            ),
        )

    report.add(
        "encryption_metadata_present",
        bool(evidence.get("encryption_algorithm"))
        and bool(evidence.get("encryption_salt_hex"))
        and bool(evidence.get("encryption_nonce_hex")),
        "Public encryption parameters (algorithm, salt, nonce) are recorded; "
        "the password itself is never stored",
    )
    return report.result()


# ── 4. Merkle proof ───────────────────────────────────────────────


def verify_merkle_standard(file_path, proof_path, batch_evidence_path=None) -> dict:
    """Verify a file against its Merkle proof and (optionally) batch record."""
    from proof_client.merkle_tree import verify_proof

    report = _Report(EVIDENCE_TYPE_MERKLE_PROOF)
    proof = _load_json(report, Path(proof_path), "proof")
    if proof is None:
        return report.result()

    _check_schema(report, proof, validator=validate_merkle_proof)
    computed = _check_file_hash(report, Path(file_path), proof.get("file_hash", ""))

    if computed:
        root_ok = verify_proof(
            computed, proof.get("proof", []), proof.get("merkle_root", "")
        )
        report.add(
            "merkle_root_recomputed",
            root_ok,
            (
                "Recomputed Merkle root equals the proof's merkle_root"
                if root_ok
                else "Recomputed root does not match the proof's merkle_root"
            ),
        )

    if batch_evidence_path is not None:
        batch = _load_json(report, Path(batch_evidence_path), "batch_evidence")
        if batch is not None:
            same_root = (
                str(batch.get("merkle_root", "")).lower()
                == str(proof.get("merkle_root", "")).lower()
            )
            report.add(
                "batch_root_matches",
                same_root,
                (
                    "Batch evidence and proof share the same Merkle root"
                    if same_root
                    else "Batch evidence merkle_root differs from the proof's"
                ),
            )
            report.add(
                "onchain_reference_present",
                bool(batch.get("transaction_hash")),
                "Batch evidence carries the registration transaction hash "
                "(run: python -m proof_client.verify_merkle_proof --chain "
                "to query the chain)"
                if batch.get("transaction_hash")
                else "Batch evidence has no transaction hash",
            )
    return report.result()


# ── 5. Deployment record ──────────────────────────────────────────


def verify_deployment_standard(deployment_record_path) -> dict:
    """Verify a deployment record's internal consistency (offline)."""
    report = _Report(EVIDENCE_TYPE_DEPLOYMENT)
    record = _load_json(report, Path(deployment_record_path), "deployment_record")
    if record is None:
        return report.result()

    _check_schema(report, record, validator=validate_deployment_record)

    report.add(
        "onchain_reference_present",
        bool(record.get("transaction_hash")),
        (
            "Record carries the deployment transaction hash; confirm via an "
            "RPC node or the recorded explorer_url"
            if record.get("transaction_hash")
            else "Record has no deployment transaction hash"
        ),
    )

    explorer = record.get("explorer_url", "")
    tx = record.get("transaction_hash", "")
    if explorer and tx:
        tx0x = tx if tx.startswith("0x") else f"0x{tx}"
        report.add(
            "explorer_url_references_tx",
            tx0x in explorer or tx in explorer,
            (
                "explorer_url references the deployment transaction"
                if (tx0x in explorer or tx in explorer)
                else "explorer_url does not contain the transaction hash"
            ),
        )
    return report.result()


# ── 6. Evidence package ───────────────────────────────────────────


def verify_package_standard(package_dir) -> dict:
    """Verify an extracted evidence package directory against its manifest."""
    from proof_client.manifest import verify_manifest
    from proof_client.evidence_validator import validate_package_manifest

    report = _Report(EVIDENCE_TYPE_PACKAGE)
    package_dir = Path(package_dir)
    manifest = _load_json(report, package_dir / "manifest.json", "manifest")
    if manifest is None:
        return report.result()

    _check_schema(report, manifest, validator=validate_package_manifest)

    ok, errors = verify_manifest(package_dir)
    report.add(
        "manifest_checksums_match",
        ok,
        (
            f"All {len(manifest.get('files', []))} files match their "
            "SHA-256 checksums"
            if ok
            else "; ".join(errors)
        ),
    )

    evidence_files = list((package_dir / "evidence").glob("*.json"))
    report.add(
        "evidence_json_present",
        bool(evidence_files),
        (
            f"Found {len(evidence_files)} evidence JSON file(s)"
            if evidence_files
            else "No evidence/*.json found in the package"
        ),
    )
    for ev_path in evidence_files:
        try:
            ev = json.loads(ev_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            report.add(f"evidence_valid:{ev_path.name}", False, "Not valid JSON")
            continue
        inner = validate_any(ev)
        report.add(
            f"evidence_valid:{ev_path.name}",
            inner["status"] == "valid",
            (
                f"Valid {inner['evidence_type']} evidence"
                if inner["status"] == "valid"
                else "; ".join(inner["errors"])
            ),
        )
    return report.result()
