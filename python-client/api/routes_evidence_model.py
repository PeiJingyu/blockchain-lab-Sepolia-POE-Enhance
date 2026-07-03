"""
routes_evidence_model.py — Stage 14 evidence model endpoints.

Exposes Evidence Model v1.0 as an API surface:

  GET  /evidence-model                        — model summary
  GET  /evidence-model/schema                 — field-level schema description
  GET  /evidence-model/verification-standard  — verification procedures
  GET  /evidence-model/proof-boundaries       — per-type proof boundaries
  POST /evidence-model/validate               — validate an evidence JSON body
  POST /evidence-model/explain                — explain an evidence JSON body
  GET  /evidence-model/explain/{file_hash}    — explain a stored evidence record
"""

from fastapi import APIRouter, Body, HTTPException

from proof_client.evidence_explainer import explain_evidence
from proof_client.evidence_model import (
    EVIDENCE_TYPES,
    PROOF_BOUNDARIES,
    model_summary,
)
from proof_client.evidence_validator import validate_any

router = APIRouter()


# ── Schema description (field-level, for the /schema endpoint) ────

_COMMON_VERSION_FIELDS = [
    {"name": "evidence_model_version", "type": "string", "required": False,
     "description": "Evidence Model version; missing = legacy pre-v1.0"},
    {"name": "schema_version", "type": "string", "required": False,
     "description": "Evidence Schema version"},
    {"name": "verification_standard_version", "type": "string",
     "required": False, "description": "Verification Standard version"},
    {"name": "evidence_type", "type": "string", "required": False,
     "description": "Semantic evidence type (see supported_evidence_types)"},
]

_SCHEMA_FIELDS = {
    "evidence_record": [
        {"name": "file_name", "type": "string", "required": True,
         "description": "Original file name"},
        {"name": "file_hash", "type": "string", "required": True,
         "description": "0x-prefixed SHA-256 of the original file; the "
                        "primary evidence hash registered on-chain"},
        {"name": "uri", "type": "string", "required": True,
         "description": "URI stored alongside the hash on-chain"},
        {"name": "tx_hash", "type": "string", "required": False,
         "description": "Registration transaction hash"},
        {"name": "block_number", "type": "integer", "required": False,
         "description": "Block containing the registration"},
        {"name": "owner", "type": "string", "required": False,
         "description": "Registrant wallet address"},
        {"name": "network_key", "type": "string", "required": False,
         "description": "Machine-readable network key, e.g. sepolia"},
        {"name": "chain_id", "type": "integer", "required": False,
         "description": "EIP-155 chain ID"},
        {"name": "contract_address", "type": "string", "required": False,
         "description": "ProofOfExistence contract address"},
        {"name": "ipfs_cid", "type": "string", "required": False,
         "description": "IPFS content identifier of a retrievable copy"},
        {"name": "is_encrypted", "type": "boolean", "required": False,
         "description": "True when only ciphertext was uploaded to IPFS"},
        {"name": "encrypted_file_hash", "type": "string", "required": False,
         "description": "SHA-256 of the ciphertext (required if encrypted)"},
        *_COMMON_VERSION_FIELDS,
    ],
    "batch_evidence": [
        {"name": "batch_id", "type": "string", "required": True,
         "description": "Batch identifier"},
        {"name": "merkle_root", "type": "string", "required": True,
         "description": "0x-prefixed Merkle root registered on-chain"},
        {"name": "file_count", "type": "integer", "required": True,
         "description": "Number of files in the batch (>= 1)"},
        {"name": "transaction_hash", "type": "string", "required": False,
         "description": "Registration transaction hash"},
        {"name": "network_key", "type": "string", "required": False,
         "description": "Machine-readable network key"},
        *_COMMON_VERSION_FIELDS,
    ],
    "merkle_proof": [
        {"name": "file_hash", "type": "string", "required": True,
         "description": "0x-prefixed SHA-256 leaf hash of the file"},
        {"name": "merkle_root", "type": "string", "required": True,
         "description": "Root the proof resolves to"},
        {"name": "leaf_index", "type": "integer", "required": True,
         "description": "Zero-based leaf position"},
        {"name": "proof", "type": "array", "required": True,
         "description": "Sibling steps: {position: left|right, hash: 0x…}"},
        *_COMMON_VERSION_FIELDS,
    ],
    "deployment_record": [
        {"name": "contract_name", "type": "string", "required": True,
         "description": "Deployed contract name"},
        {"name": "network_key", "type": "string", "required": True,
         "description": "Machine-readable network key"},
        {"name": "chain_id", "type": "integer", "required": True,
         "description": "EIP-155 chain ID (positive)"},
        {"name": "contract_address", "type": "string", "required": True,
         "description": "Deployed contract address"},
        {"name": "transaction_hash", "type": "string", "required": False,
         "description": "Deployment transaction hash"},
        *_COMMON_VERSION_FIELDS,
    ],
    "gas_study_record": [
        {"name": "study_id", "type": "string", "required": True,
         "description": "Gas study identifier"},
        {"name": "workflow", "type": "string", "required": True,
         "description": "Measured workflow (single record only)"},
        {"name": "network_key", "type": "string", "required": True,
         "description": "Machine-readable network key"},
        {"name": "chain_id", "type": "integer", "required": True,
         "description": "EIP-155 chain ID (positive)"},
        {"name": "gas_used", "type": "integer", "required": False,
         "description": "Gas consumed (from the receipt)"},
        *_COMMON_VERSION_FIELDS,
    ],
    "package_manifest": [
        {"name": "package_type", "type": "string", "required": True,
         "description": "Must be ProofOfExistenceEvidencePackage"},
        {"name": "files", "type": "array", "required": True,
         "description": "Entries of {path, sha256} for every packaged file"},
        *_COMMON_VERSION_FIELDS,
    ],
}

_VERIFICATION_PROCEDURES = [
    {
        "evidence_type": "single_file",
        "inputs": ["original file", "evidence JSON"],
        "steps": [
            "Validate the evidence JSON against Evidence Schema v1.0",
            "Recompute the file's SHA-256 and compare with file_hash",
            "Confirm the registration on-chain via verify(fileHash) or the "
            "recorded explorer URL",
        ],
        "tool": "python -m proof_client.verify_file <file>",
    },
    {
        "evidence_type": "ipfs",
        "inputs": ["original file", "evidence JSON with ipfs_cid"],
        "steps": [
            "Run the single_file procedure",
            "Download the CID from IPFS and confirm its SHA-256 equals "
            "file_hash",
        ],
        "tool": "python -m proof_client.verify_ipfs --hash <file_hash>",
    },
    {
        "evidence_type": "encrypted_ipfs",
        "inputs": ["original file", "ciphertext", "evidence JSON", "password"],
        "steps": [
            "Recompute the plaintext SHA-256 and compare with file_hash",
            "Recompute the ciphertext SHA-256 and compare with "
            "encrypted_file_hash",
            "Download the ciphertext from IPFS, decrypt with the password, "
            "and confirm the recovered file's SHA-256 equals file_hash",
        ],
        "tool": "python -m proof_client.verify_encrypted_ipfs --hash <file_hash>",
    },
    {
        "evidence_type": "merkle_proof",
        "inputs": ["member file", "proof JSON", "batch evidence JSON"],
        "steps": [
            "Recompute the file's SHA-256 and compare with the proof's "
            "file_hash",
            "Recompute the Merkle root from the proof steps and compare "
            "with merkle_root",
            "Confirm the root's on-chain registration",
        ],
        "tool": "python -m proof_client.verify_merkle_proof --file <f> "
                "--proof <p> --chain",
    },
    {
        "evidence_type": "deployment",
        "inputs": ["deployment record JSON"],
        "steps": [
            "Validate the record against Evidence Schema v1.0",
            "Fetch the deployment transaction via RPC or explorer",
            "Confirm contract code exists at the recorded address",
        ],
        "tool": "python -m proof_client.validate_evidence "
                "<deployment_record.json>",
    },
    {
        "evidence_type": "gas_study",
        "inputs": ["gas_study.json"],
        "steps": [
            "Validate the study against Evidence Schema v1.0",
            "Cross-check each transaction receipt (gasUsed, "
            "effectiveGasPrice) via RPC or explorer",
        ],
        "tool": "python -m proof_client.validate_evidence <gas_study.json>",
    },
    {
        "evidence_type": "evidence_package",
        "inputs": ["package ZIP or extracted directory"],
        "steps": [
            "Verify every file against its manifest.json checksum",
            "Validate and verify the inner evidence records",
        ],
        "tool": "python -m proof_client.verify_package <package.zip>",
    },
]


# ── Endpoints ─────────────────────────────────────────────────────


@router.get("")
def get_evidence_model():
    """Evidence Model v1.0 summary."""
    return {"status": "ok", **model_summary()}


@router.get("/schema")
def get_evidence_schema():
    """Field-level Evidence Schema v1.0 description."""
    summary = model_summary()
    return {
        "status": "ok",
        "schema_version": summary["schema_version"],
        "record_schemas": _SCHEMA_FIELDS,
    }


@router.get("/verification-standard")
def get_verification_standard():
    """Verification Standard v1.0 procedures per evidence type."""
    summary = model_summary()
    return {
        "status": "ok",
        "verification_standard_version": summary[
            "verification_standard_version"
        ],
        "procedures": _VERIFICATION_PROCEDURES,
    }


@router.get("/proof-boundaries")
def get_proof_boundaries():
    """Per-type proof boundaries (what is / is not proven)."""
    return {
        "status": "ok",
        "proof_boundaries": PROOF_BOUNDARIES,
    }


@router.post("/validate")
def post_validate(evidence: dict = Body(...)):
    """Validate an evidence JSON object against Evidence Schema v1.0."""
    result = validate_any(evidence)
    return {"status": "ok", "validation": result}


@router.post("/explain")
def post_explain(evidence: dict = Body(...)):
    """Explain an evidence JSON object in human-readable terms."""
    explanation = explain_evidence(evidence)
    if not explanation["evidence_type"]:
        raise HTTPException(
            status_code=422,
            detail="Could not classify the submitted object as any "
                   f"supported evidence type ({', '.join(EVIDENCE_TYPES)})",
        )
    return {"status": "ok", "explanation": explanation}


@router.get("/explain/{file_hash}")
def get_explain_stored(file_hash: str):
    """Explain a stored evidence record looked up by file hash."""
    from api import services

    record = services.get_evidence_by_hash(file_hash)
    if record is None:
        raise HTTPException(
            status_code=404,
            detail=f"No evidence found for hash: {file_hash}",
        )
    return {"status": "ok", "explanation": explain_evidence(record)}
