"""
evidence_validator.py — Evidence Schema v1.0 validation (Stage 14)

Checks that evidence JSON objects conform to Evidence Schema v1.0:
required fields, field types, hash/address/tx-hash formats, network
fields, non-negative gas values, and version metadata.

Legacy compatibility: records without evidence_model_version are accepted
and reported as valid with a "legacy" warning — the on-disk schema has been
backward-compatible since Stage 5.

Functions (each takes a dict, returns a result dict):
  validate_evidence_record()
  validate_batch_evidence()
  validate_deployment_record()
  validate_gas_study_record()
  validate_merkle_proof()
  validate_package_manifest()
  validate_any()                — classify then dispatch

Result shape:
  {"status": "valid"|"invalid", "evidence_type": ..., "schema_version": ...,
   "errors": [...], "warnings": [...]}

CLI:
  python -m proof_client.validate_evidence evidence.json
"""

import re
from typing import Any

from proof_client.evidence_model import (
    EVIDENCE_TYPE_DEPLOYMENT,
    EVIDENCE_TYPE_GAS_STUDY,
    EVIDENCE_TYPE_MERKLE_BATCH,
    EVIDENCE_TYPE_MERKLE_PROOF,
    EVIDENCE_TYPE_PACKAGE,
    EVIDENCE_TYPES,
    SCHEMA_VERSION,
    classify_evidence,
    is_legacy,
)


# ── Format helpers ────────────────────────────────────────────────

_HASH_RE = re.compile(r"^0x[0-9a-fA-F]{64}$")
_BARE_HASH_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_ADDRESS_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")


def is_valid_hash(value: Any) -> bool:
    """True for a 0x-prefixed 32-byte hex string (SHA-256 / Merkle root)."""
    return isinstance(value, str) and bool(_HASH_RE.match(value))


def is_valid_bare_or_prefixed_hash(value: Any) -> bool:
    """True for a 32-byte hex string with or without the 0x prefix."""
    return isinstance(value, str) and bool(
        _HASH_RE.match(value) or _BARE_HASH_RE.match(value)
    )


def is_valid_address(value: Any) -> bool:
    """True for a 0x-prefixed 20-byte hex Ethereum address."""
    return isinstance(value, str) and bool(_ADDRESS_RE.match(value))


def is_valid_tx_hash(value: Any) -> bool:
    """True for a transaction hash (32-byte hex, 0x prefix optional)."""
    return is_valid_bare_or_prefixed_hash(value)


# ── Internal check machinery ──────────────────────────────────────


class _Checker:
    """Accumulates errors and warnings for one validation run."""

    def __init__(self, data: dict):
        self.data = data
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def require(self, field: str, types: tuple | type) -> Any:
        """Field must exist and have the right type."""
        if field not in self.data:
            self.errors.append(f"missing required field: {field}")
            return None
        value = self.data[field]
        if not isinstance(value, types):
            tname = types.__name__ if isinstance(types, type) else (
                " or ".join(t.__name__ for t in types)
            )
            self.errors.append(f"{field} must be of type {tname}")
            return None
        # bool is an int subclass; reject True/False where an int is expected.
        if types in (int, (int,)) and isinstance(value, bool):
            self.errors.append(f"{field} must be an integer, not a boolean")
            return None
        return value

    def require_hash(self, field: str, allow_bare: bool = False) -> None:
        value = self.require(field, str)
        if value is None:
            return
        ok = (
            is_valid_bare_or_prefixed_hash(value)
            if allow_bare
            else is_valid_hash(value)
        )
        if not ok:
            self.errors.append(
                f"{field} must be a 0x-prefixed 32-byte hex string"
            )

    def require_non_negative(self, field: str) -> None:
        value = self.require(field, int)
        if value is not None and value < 0:
            self.errors.append(f"{field} must be non-negative")

    def optional_address(self, field: str) -> None:
        value = self.data.get(field, "")
        if value and not is_valid_address(value):
            self.errors.append(
                f"{field} must be a 0x-prefixed 20-byte hex address"
            )

    def optional_tx_hash(self, field: str) -> None:
        value = self.data.get(field, "")
        if value and not is_valid_tx_hash(value):
            self.errors.append(f"{field} must be a 32-byte hex transaction hash")

    def warn_if_missing(self, field: str, message: str | None = None) -> None:
        if not self.data.get(field):
            self.warnings.append(message or f"{field} missing")

    def check_versions(self) -> None:
        """Version-field checks shared by every record type."""
        if is_legacy(self.data):
            self.warnings.append(
                "evidence_model_version missing; treating as legacy "
                "pre-v1.0 evidence"
            )
        else:
            declared = self.data.get("schema_version", "")
            if declared and declared != SCHEMA_VERSION:
                self.warnings.append(
                    f"schema_version {declared!r} differs from the current "
                    f"schema version {SCHEMA_VERSION!r}"
                )

    def result(self, evidence_type: str) -> dict:
        return {
            "status": "invalid" if self.errors else "valid",
            "evidence_type": evidence_type,
            "schema_version": SCHEMA_VERSION,
            "errors": self.errors,
            "warnings": self.warnings,
        }


def _not_a_dict_result(evidence_type: str = "") -> dict:
    return {
        "status": "invalid",
        "evidence_type": evidence_type,
        "schema_version": SCHEMA_VERSION,
        "errors": ["evidence must be a JSON object"],
        "warnings": [],
    }


# ── Validators ────────────────────────────────────────────────────


def validate_evidence_record(data: dict) -> dict:
    """Validate a single-file / IPFS / encrypted-IPFS EvidenceRecord dict."""
    if not isinstance(data, dict):
        return _not_a_dict_result()
    c = _Checker(data)

    c.require("file_name", str)
    c.require_hash("file_hash")
    c.require("uri", str)
    c.optional_tx_hash("tx_hash")
    c.optional_address("owner")
    c.optional_address("contract_address")

    for field in ("block_number", "gas_used", "timestamp"):
        if field in data:
            c.require_non_negative(field)

    if "chain_id" in data and (
        isinstance(data["chain_id"], bool) or not isinstance(data["chain_id"], int)
    ):
        c.errors.append("chain_id must be an integer")

    for field in ("effective_gas_price_wei", "total_fee_wei"):
        if field in data:
            c.require_non_negative(field)

    c.warn_if_missing(
        "network_key",
        "network_key missing; verifiers cannot resolve the network "
        "configuration automatically",
    )

    # Explorer URL should live on the record's own network.
    base = data.get("explorer_base_url", "")
    tx_url = data.get("explorer_tx_url", "")
    if base and tx_url and not tx_url.startswith(base):
        c.warnings.append(
            "explorer_tx_url does not start with explorer_base_url; "
            "the explorer link may point at a different network"
        )

    # Encrypted records must carry the ciphertext hash.
    if data.get("is_encrypted"):
        enc_hash = data.get("encrypted_file_hash", "")
        if not enc_hash:
            c.errors.append(
                "is_encrypted is true but encrypted_file_hash is missing"
            )
        elif not is_valid_bare_or_prefixed_hash(enc_hash):
            c.errors.append(
                "encrypted_file_hash must be a 32-byte hex string"
            )

    c.check_versions()
    return c.result(classify_evidence(data))


def validate_batch_evidence(data: dict) -> dict:
    """Validate a BatchEvidence dict (Merkle batch registration)."""
    if not isinstance(data, dict):
        return _not_a_dict_result(EVIDENCE_TYPE_MERKLE_BATCH)
    c = _Checker(data)

    c.require("batch_id", str)
    c.require_hash("merkle_root")
    file_count = c.require("file_count", int)
    if file_count is not None and file_count < 1:
        c.errors.append("file_count must be >= 1")

    if "chain_id" in data and (
        isinstance(data["chain_id"], bool) or not isinstance(data["chain_id"], int)
    ):
        c.errors.append("chain_id must be an integer")

    c.optional_address("contract_address")
    c.optional_address("owner_address")
    c.optional_tx_hash("transaction_hash")

    for field in ("gas_used", "total_fee_wei", "cost_per_file_wei",
                  "block_number", "block_timestamp"):
        if field in data:
            c.require_non_negative(field)

    c.warn_if_missing(
        "network_key",
        "network_key missing; verifiers cannot resolve the network "
        "configuration automatically",
    )
    c.check_versions()
    return c.result(EVIDENCE_TYPE_MERKLE_BATCH)


def validate_deployment_record(data: dict) -> dict:
    """Validate a DeploymentRecord dict."""
    if not isinstance(data, dict):
        return _not_a_dict_result(EVIDENCE_TYPE_DEPLOYMENT)
    c = _Checker(data)

    c.require("contract_name", str)
    c.require("network_key", str)

    chain_id = c.require("chain_id", int)
    if chain_id is not None and chain_id <= 0:
        c.errors.append("chain_id must be a positive integer")

    address = c.require("contract_address", str)
    if address is not None and not is_valid_address(address):
        c.errors.append(
            "contract_address must be a 0x-prefixed 20-byte hex address"
        )
    c.optional_address("deployer_address")
    c.optional_tx_hash("transaction_hash")

    for field in ("gas_used", "effective_gas_price_wei", "deployment_fee_wei",
                  "block_number", "block_timestamp"):
        if field in data:
            c.require_non_negative(field)

    c.check_versions()
    return c.result(EVIDENCE_TYPE_DEPLOYMENT)


def validate_gas_study_record(data: dict) -> dict:
    """Validate a GasStudyRecord dict or a full gas_study.json dict."""
    if not isinstance(data, dict):
        return _not_a_dict_result(EVIDENCE_TYPE_GAS_STUDY)
    c = _Checker(data)

    c.require("study_id", str)

    if "records" in data:
        # Full study document: validate each inner record.
        records = data["records"]
        if not isinstance(records, list):
            c.errors.append("records must be a list")
        else:
            for i, rec in enumerate(records):
                inner = validate_gas_study_record(rec)
                for err in inner["errors"]:
                    c.errors.append(f"records[{i}]: {err}")
        chain_id = data.get("chain_id")
        if chain_id is not None and (
            isinstance(chain_id, bool) or not isinstance(chain_id, int)
        ):
            c.errors.append("chain_id must be an integer")
    else:
        # Single transaction record.
        c.require("workflow", str)
        c.require("network_key", str)
        chain_id = c.require("chain_id", int)
        if chain_id is not None and chain_id <= 0:
            c.errors.append("chain_id must be a positive integer")
        c.optional_tx_hash("transaction_hash")
        for field in ("gas_used", "effective_gas_price_wei", "total_fee_wei",
                      "cost_per_file_wei", "block_number"):
            if field in data:
                c.require_non_negative(field)
        file_count = data.get("file_count")
        if file_count is not None and (
            isinstance(file_count, bool)
            or not isinstance(file_count, int)
            or file_count < 1
        ):
            c.errors.append("file_count must be an integer >= 1")

    c.check_versions()
    return c.result(EVIDENCE_TYPE_GAS_STUDY)


def validate_merkle_proof(data: dict) -> dict:
    """Validate a per-file Merkle proof JSON dict."""
    if not isinstance(data, dict):
        return _not_a_dict_result(EVIDENCE_TYPE_MERKLE_PROOF)
    c = _Checker(data)

    c.require_hash("file_hash")
    c.require_hash("merkle_root")

    leaf_index = c.require("leaf_index", int)
    if leaf_index is not None and leaf_index < 0:
        c.errors.append("leaf_index must be non-negative")

    steps = c.require("proof", list)
    if steps is not None:
        for i, step in enumerate(steps):
            if not isinstance(step, dict):
                c.errors.append(f"proof[{i}] must be an object")
                continue
            if step.get("position") not in ("left", "right"):
                c.errors.append(
                    f"proof[{i}].position must be 'left' or 'right'"
                )
            if not is_valid_hash(step.get("hash", "")):
                c.errors.append(
                    f"proof[{i}].hash must be a 0x-prefixed 32-byte hex string"
                )

    c.optional_tx_hash("transaction_hash")
    c.warn_if_missing(
        "network_key",
        "network_key missing; on-chain verification will fall back to "
        "the default network",
    )
    c.check_versions()
    return c.result(EVIDENCE_TYPE_MERKLE_PROOF)


def validate_package_manifest(data: dict) -> dict:
    """Validate an evidence package manifest.json dict."""
    if not isinstance(data, dict):
        return _not_a_dict_result(EVIDENCE_TYPE_PACKAGE)
    c = _Checker(data)

    package_type = c.require("package_type", str)
    if (
        package_type is not None
        and package_type != "ProofOfExistenceEvidencePackage"
    ):
        c.errors.append(
            "package_type must be 'ProofOfExistenceEvidencePackage'"
        )

    files = c.require("files", list)
    if files is not None:
        if not files:
            c.warnings.append("manifest lists no files")
        for i, entry in enumerate(files):
            if not isinstance(entry, dict):
                c.errors.append(f"files[{i}] must be an object")
                continue
            if not entry.get("path"):
                c.errors.append(f"files[{i}].path is missing")
            sha = entry.get("sha256", "")
            if not is_valid_bare_or_prefixed_hash(sha):
                c.errors.append(
                    f"files[{i}].sha256 must be a 32-byte hex string"
                )

    c.check_versions()
    return c.result(EVIDENCE_TYPE_PACKAGE)


# ── Dispatcher ────────────────────────────────────────────────────

_VALIDATORS = {
    "single_file": validate_evidence_record,
    "ipfs": validate_evidence_record,
    "encrypted_ipfs": validate_evidence_record,
    EVIDENCE_TYPE_MERKLE_BATCH: validate_batch_evidence,
    EVIDENCE_TYPE_MERKLE_PROOF: validate_merkle_proof,
    EVIDENCE_TYPE_DEPLOYMENT: validate_deployment_record,
    EVIDENCE_TYPE_GAS_STUDY: validate_gas_study_record,
    EVIDENCE_TYPE_PACKAGE: validate_package_manifest,
}


def validate_any(data: dict) -> dict:
    """Classify an evidence dict and run the matching validator."""
    if not isinstance(data, dict):
        return _not_a_dict_result()
    evidence_type = classify_evidence(data)
    if evidence_type not in EVIDENCE_TYPES:
        return {
            "status": "invalid",
            "evidence_type": "",
            "schema_version": SCHEMA_VERSION,
            "errors": [
                "unrecognised evidence object: could not classify it as any "
                "supported evidence type"
            ],
            "warnings": [],
        }
    return _VALIDATORS[evidence_type](data)
