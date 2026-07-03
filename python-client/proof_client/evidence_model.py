"""
evidence_model.py — Evidence Model v1.0 (Stage 14)

Single source of truth for the Stage 14 evidence standardisation layer:

  - version constants (evidence model / schema / verification standard)
  - the closed set of semantic evidence types
  - per-type proof boundaries (what each evidence type proves and
    does NOT prove)
  - the Proof Boundary Notice used on certificates and reports
  - evidence-type classification for arbitrary evidence JSON dicts

Every other Stage 14 module (validator, explainer, verification standard,
API routes, dashboard pages, certificates) imports from here so the model
is defined exactly once.

See docs/evidence_model_v1.md for the narrative specification.
"""

from typing import Any


# ── Version constants ─────────────────────────────────────────────

EVIDENCE_MODEL_VERSION = "1.0"
SCHEMA_VERSION = "1.0"
VERIFICATION_STANDARD_VERSION = "1.0"
VERIFICATION_STANDARD_NAME = f"Verification Standard v{VERIFICATION_STANDARD_VERSION}"

# Value used when a record predates Stage 14 and carries no version fields.
LEGACY_MODEL_LABEL = "legacy-pre-1.0"


def version_fields() -> dict:
    """Return the standard version fields for embedding in new evidence."""
    return {
        "evidence_model_version": EVIDENCE_MODEL_VERSION,
        "schema_version": SCHEMA_VERSION,
        "verification_standard_version": VERIFICATION_STANDARD_VERSION,
    }


# ── Semantic evidence types ───────────────────────────────────────

EVIDENCE_TYPE_SINGLE_FILE = "single_file"
EVIDENCE_TYPE_IPFS = "ipfs"
EVIDENCE_TYPE_ENCRYPTED_IPFS = "encrypted_ipfs"
EVIDENCE_TYPE_MERKLE_BATCH = "merkle_batch"
EVIDENCE_TYPE_MERKLE_PROOF = "merkle_proof"
EVIDENCE_TYPE_DEPLOYMENT = "deployment"
EVIDENCE_TYPE_GAS_STUDY = "gas_study"
EVIDENCE_TYPE_PACKAGE = "evidence_package"

EVIDENCE_TYPES = (
    EVIDENCE_TYPE_SINGLE_FILE,
    EVIDENCE_TYPE_IPFS,
    EVIDENCE_TYPE_ENCRYPTED_IPFS,
    EVIDENCE_TYPE_MERKLE_BATCH,
    EVIDENCE_TYPE_MERKLE_PROOF,
    EVIDENCE_TYPE_DEPLOYMENT,
    EVIDENCE_TYPE_GAS_STUDY,
    EVIDENCE_TYPE_PACKAGE,
)

EVIDENCE_TYPE_TITLES = {
    EVIDENCE_TYPE_SINGLE_FILE: "Single-file Evidence",
    EVIDENCE_TYPE_IPFS: "IPFS Evidence",
    EVIDENCE_TYPE_ENCRYPTED_IPFS: "Encrypted IPFS Evidence",
    EVIDENCE_TYPE_MERKLE_BATCH: "Merkle Batch Evidence",
    EVIDENCE_TYPE_MERKLE_PROOF: "Merkle File Proof",
    EVIDENCE_TYPE_DEPLOYMENT: "Contract Deployment Evidence",
    EVIDENCE_TYPE_GAS_STUDY: "Gas Study Evidence",
    EVIDENCE_TYPE_PACKAGE: "Evidence Package",
}


# ── Proof Boundary Notice ─────────────────────────────────────────
# The single sentence-level statement printed on every certificate.

PROOF_BOUNDARY_NOTICE = (
    "This evidence proves that the recorded cryptographic hash was "
    "registered on the specified blockchain network at or before the "
    "recorded block timestamp. It does not by itself prove copyright "
    "ownership, legal authorship, originality, or absence of infringement."
)

# System-level proof boundary (docs/threat model summary).

SYSTEM_PROVES = [
    "file hash equality (a file's SHA-256 matches the recorded hash)",
    "timestamped on-chain registration of a hash",
    "network-specific transaction existence (verifiable via RPC or explorer)",
    "Merkle inclusion of a file hash under a registered Merkle root",
    "encrypted payload integrity (ciphertext hash matches the record)",
    "deployment transaction existence for a recorded contract address",
    "gas cost as measured from actual transaction receipts",
]

SYSTEM_DOES_NOT_PROVE = [
    "copyright ownership",
    "legal authorship",
    "originality of the content",
    "absence of plagiarism",
    "truth of the file's contents",
    "identity of the owner beyond a wallet address",
    "perpetual IPFS availability of off-chain copies",
    "password strength or private-key security",
]


# ── Per-type proof boundaries ─────────────────────────────────────

PROOF_BOUNDARIES: dict[str, dict[str, list[str]]] = {
    EVIDENCE_TYPE_SINGLE_FILE: {
        "proves": [
            "The file's SHA-256 hash matches the recorded file_hash.",
            "The hash was registered on the recorded blockchain network.",
            "The registration existed at or before the recorded block timestamp.",
        ],
        "does_not_prove": [
            "The registrant is the original author of the file.",
            "The file does not infringe any third-party rights.",
            "The file's contents are true or original.",
        ],
    },
    EVIDENCE_TYPE_IPFS: {
        "proves": [
            "The file content matches the recorded SHA-256 hash.",
            "The IPFS CID addresses the same content (content-addressed).",
            "The on-chain registration proves the content hash existed at "
            "or before the recorded block timestamp.",
        ],
        "does_not_prove": [
            "IPFS nodes will keep the content available forever.",
            "The content is (or will remain) pinned.",
            "The uploader owns the copyright to the content.",
        ],
    },
    EVIDENCE_TYPE_ENCRYPTED_IPFS: {
        "proves": [
            "The original file matches the recorded plaintext SHA-256 hash.",
            "The encrypted file matches the recorded ciphertext SHA-256 hash.",
            "IPFS stores only the ciphertext, not the plaintext.",
            "The on-chain registration proves the plaintext hash existed at "
            "or before the recorded block timestamp.",
        ],
        "does_not_prove": [
            "The encryption password is unknown to third parties.",
            "The password will remain secure indefinitely.",
            "The plaintext has been published or disclosed.",
            "Copyright ownership of the plaintext.",
        ],
    },
    EVIDENCE_TYPE_MERKLE_BATCH: {
        "proves": [
            "A Merkle root covering the batch's files was registered on-chain.",
            "The root existed at or before the recorded block timestamp.",
            "Any file with a valid Merkle proof belongs to this batch.",
        ],
        "does_not_prove": [
            "Files whose proofs were not preserved can still be verified.",
            "All files in the batch are publicly visible.",
            "The batch author owns the copyright to every file.",
        ],
    },
    EVIDENCE_TYPE_MERKLE_PROOF: {
        "proves": [
            "The file's hash is a leaf of the batch's Merkle tree.",
            "The recomputed root matches the registered Merkle root.",
        ],
        "does_not_prove": [
            "Anything about files not covered by this proof.",
            "Copyright ownership of the proven file.",
        ],
    },
    EVIDENCE_TYPE_DEPLOYMENT: {
        "proves": [
            "A ProofOfExistence contract was deployed at the recorded "
            "address on the recorded network.",
            "The deployment transaction exists and is verifiable via an "
            "RPC node or block explorer.",
            "Evidence records may reference this contract address.",
        ],
        "does_not_prove": [
            "The contract code has been audited.",
            "The deployer is trustworthy.",
            "The contract is free of future vulnerabilities.",
        ],
    },
    EVIDENCE_TYPE_GAS_STUDY: {
        "proves": [
            "Under this run's conditions, the measured workflows produced "
            "the recorded gas usage and fees (from transaction receipts).",
        ],
        "does_not_prove": [
            "Future transactions will cost the same.",
            "Testnet costs equal mainnet costs.",
            "L2 fee structures will not change.",
        ],
    },
    EVIDENCE_TYPE_PACKAGE: {
        "proves": [
            "Every file listed in manifest.json matches its recorded SHA-256 "
            "checksum (the package has not been modified).",
        ],
        "does_not_prove": [
            "The package's evidence claims beyond what each inner record proves.",
            "Copyright ownership of the packaged work.",
        ],
    },
}


def proof_boundary(evidence_type: str) -> dict[str, list[str]]:
    """Return {'proves': [...], 'does_not_prove': [...]} for a type."""
    return PROOF_BOUNDARIES.get(
        evidence_type,
        {"proves": [], "does_not_prove": SYSTEM_DOES_NOT_PROVE},
    )


# ── Evidence-type classification ──────────────────────────────────


def classify_evidence(data: dict[str, Any]) -> str:
    """
    Classify an evidence JSON dict into a semantic evidence type.

    Precedence:
      1. an explicit valid ``evidence_type`` field
      2. structural markers (record_type / proof_type / characteristic keys)
      3. EvidenceRecord storage flags (encrypted → ipfs → single_file)

    Returns "" when the dict does not look like any known evidence object.
    """
    if not isinstance(data, dict):
        return ""

    explicit = data.get("evidence_type", "")
    if explicit in EVIDENCE_TYPES:
        return explicit

    record_type = data.get("record_type", "")
    if record_type == "merkle_batch":
        return EVIDENCE_TYPE_MERKLE_BATCH
    if record_type == "contract_deployment":
        return EVIDENCE_TYPE_DEPLOYMENT
    if data.get("proof_type") == "merkle_file_proof":
        return EVIDENCE_TYPE_MERKLE_PROOF
    if data.get("package_type") == "ProofOfExistenceEvidencePackage":
        return EVIDENCE_TYPE_PACKAGE

    # Gas study: a study dict has study_id + records; a single GasStudyRecord
    # has study_id + workflow.
    if "study_id" in data and ("records" in data or "workflow" in data):
        return EVIDENCE_TYPE_GAS_STUDY

    # EvidenceRecord: identified by its mandatory file fields.
    if "file_hash" in data and ("file_name" in data or "uri" in data):
        if data.get("is_encrypted") and data.get("encrypted_ipfs_cid"):
            return EVIDENCE_TYPE_ENCRYPTED_IPFS
        if data.get("ipfs_cid"):
            return EVIDENCE_TYPE_IPFS
        return EVIDENCE_TYPE_SINGLE_FILE

    return ""


def is_legacy(data: dict[str, Any]) -> bool:
    """True when the evidence dict predates Evidence Model v1.0."""
    return not data.get("evidence_model_version")


def model_summary() -> dict:
    """Machine-readable summary of Evidence Model v1.0 (used by the API)."""
    return {
        "evidence_model_version": EVIDENCE_MODEL_VERSION,
        "schema_version": SCHEMA_VERSION,
        "verification_standard_version": VERIFICATION_STANDARD_VERSION,
        "supported_evidence_types": list(EVIDENCE_TYPES),
        "proof_boundary_notice": PROOF_BOUNDARY_NOTICE,
        "system_proves": list(SYSTEM_PROVES),
        "system_does_not_prove": list(SYSTEM_DOES_NOT_PROVE),
    }
