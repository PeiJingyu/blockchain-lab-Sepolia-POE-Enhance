"""
evidence_explainer.py — Human-readable evidence explanations (Stage 14)

Translates any evidence JSON object into a plain-language explanation:
what kind of evidence it is, what it proves, what it does NOT prove, and
how a third party can verify it.

Programmatic API:
  explain_evidence(data: dict) -> dict
      {"evidence_type", "title", "summary", "facts", "proves",
       "does_not_prove", "verification_hint", "explanation_text"}

CLI:
  python -m proof_client.evidence_explainer evidence.json
  python -m proof_client.explain_evidence evidence.json     (alias)
"""

import json
import sys
from pathlib import Path

from proof_client.evidence_model import (
    EVIDENCE_TYPE_DEPLOYMENT,
    EVIDENCE_TYPE_ENCRYPTED_IPFS,
    EVIDENCE_TYPE_GAS_STUDY,
    EVIDENCE_TYPE_IPFS,
    EVIDENCE_TYPE_MERKLE_BATCH,
    EVIDENCE_TYPE_MERKLE_PROOF,
    EVIDENCE_TYPE_PACKAGE,
    EVIDENCE_TYPE_SINGLE_FILE,
    EVIDENCE_TYPE_TITLES,
    LEGACY_MODEL_LABEL,
    classify_evidence,
    is_legacy,
    proof_boundary,
)


# ── Per-type fact extraction ──────────────────────────────────────


def _network_phrase(data: dict) -> str:
    network = data.get("network") or data.get("network_display_name") or ""
    chain_id = data.get("chain_id", 0)
    if network and chain_id:
        return f"{network} (chain ID {chain_id})"
    return network or "an unspecified network"


def _record_facts(data: dict) -> list[str]:
    facts = [f"File: {data.get('file_name', 'unknown')}"]
    facts.append(f"SHA-256 hash: {data.get('file_hash', 'unknown')}")
    if data.get("tx_hash"):
        tx = data["tx_hash"]
        facts.append(f"Registered in transaction 0x{tx.removeprefix('0x')}")
    if data.get("block_number"):
        facts.append(f"Included in block {data['block_number']}")
    if data.get("contract_address"):
        facts.append(f"Contract: {data['contract_address']}")
    facts.append(f"Network: {_network_phrase(data)}")
    if data.get("ipfs_cid"):
        facts.append(f"IPFS CID: {data['ipfs_cid']}")
    if data.get("is_encrypted"):
        facts.append(
            f"Encrypted with {data.get('encryption_algorithm', 'unknown')} "
            "before upload; IPFS stores only ciphertext"
        )
        if data.get("encrypted_file_hash"):
            facts.append(f"Ciphertext SHA-256: {data['encrypted_file_hash']}")
    return facts


def _batch_facts(data: dict) -> list[str]:
    facts = [
        f"Batch ID: {data.get('batch_id', 'unknown')}",
        f"Files covered: {data.get('file_count', '?')}",
        f"Merkle root: {data.get('merkle_root', 'unknown')}",
        f"Network: {_network_phrase(data)}",
    ]
    if data.get("transaction_hash"):
        facts.append(f"Registered in transaction {data['transaction_hash']}")
    if data.get("block_number"):
        facts.append(f"Included in block {data['block_number']}")
    if data.get("cost_per_file_eth"):
        facts.append(
            f"Cost per file: {data['cost_per_file_eth']} "
            f"{data.get('native_token_symbol', 'ETH')}"
        )
    return facts


def _proof_facts(data: dict) -> list[str]:
    return [
        f"File: {data.get('file_name', data.get('relative_path', 'unknown'))}",
        f"Leaf hash: {data.get('file_hash', 'unknown')}",
        f"Leaf index: {data.get('leaf_index', '?')} in batch "
        f"{data.get('batch_id', 'unknown')}",
        f"Merkle root: {data.get('merkle_root', 'unknown')}",
        f"Proof steps: {len(data.get('proof', []))}",
        f"Network: {_network_phrase(data)}",
    ]


def _deployment_facts(data: dict) -> list[str]:
    facts = [
        f"Contract: {data.get('contract_name', 'unknown')} at "
        f"{data.get('contract_address', 'unknown')}",
        f"Network: {_network_phrase(data)}",
        f"Deployer: {data.get('deployer_address', 'unknown')}",
    ]
    if data.get("transaction_hash"):
        facts.append(f"Deployment transaction: {data['transaction_hash']}")
    if data.get("block_number"):
        facts.append(f"Included in block {data['block_number']}")
    if data.get("deployment_fee_eth"):
        facts.append(f"Deployment fee: {data['deployment_fee_eth']} ETH")
    return facts


def _gas_study_facts(data: dict) -> list[str]:
    facts = [
        f"Study ID: {data.get('study_id', 'unknown')}",
        f"Network: {_network_phrase(data)}",
    ]
    if "records" in data:
        facts.append(f"Measured transactions: {len(data.get('records', []))}")
        facts.append(f"Workflows: {', '.join(data.get('workflows', []))}")
    else:
        facts.append(f"Workflow: {data.get('workflow', 'unknown')}")
        facts.append(
            f"Gas used: {data.get('gas_used', 0)} · fee "
            f"{data.get('total_fee_eth', '?')} "
            f"{data.get('native_token_symbol', 'ETH')}"
        )
    return facts


def _package_facts(data: dict) -> list[str]:
    return [
        f"Package type: {data.get('package_type', 'unknown')}",
        f"Files listed in manifest: {len(data.get('files', []))}",
        f"Generated at: {data.get('generated_at_utc', 'unknown')}",
    ]


_FACT_BUILDERS = {
    EVIDENCE_TYPE_SINGLE_FILE: _record_facts,
    EVIDENCE_TYPE_IPFS: _record_facts,
    EVIDENCE_TYPE_ENCRYPTED_IPFS: _record_facts,
    EVIDENCE_TYPE_MERKLE_BATCH: _batch_facts,
    EVIDENCE_TYPE_MERKLE_PROOF: _proof_facts,
    EVIDENCE_TYPE_DEPLOYMENT: _deployment_facts,
    EVIDENCE_TYPE_GAS_STUDY: _gas_study_facts,
    EVIDENCE_TYPE_PACKAGE: _package_facts,
}

_SUMMARIES = {
    EVIDENCE_TYPE_SINGLE_FILE: (
        "This is a single-file proof-of-existence evidence record. A file's "
        "SHA-256 hash was registered on a blockchain, anchoring the file to "
        "a point in time."
    ),
    EVIDENCE_TYPE_IPFS: (
        "This is an IPFS-backed proof-of-existence evidence record. The "
        "file's SHA-256 hash was registered on a blockchain and a retrievable "
        "copy of the content was uploaded to IPFS."
    ),
    EVIDENCE_TYPE_ENCRYPTED_IPFS: (
        "This is an encrypted-IPFS proof-of-existence evidence record. The "
        "file was encrypted locally before upload, so IPFS stores only "
        "ciphertext, while the on-chain hash anchors the original plaintext."
    ),
    EVIDENCE_TYPE_MERKLE_BATCH: (
        "This is a Merkle batch evidence record. Many files were combined "
        "into one Merkle tree and only the root was registered on-chain, so "
        "one transaction anchors the whole batch."
    ),
    EVIDENCE_TYPE_MERKLE_PROOF: (
        "This is a per-file Merkle proof. Together with the batch's "
        "registered Merkle root, it shows that one specific file belongs to "
        "an on-chain registered batch."
    ),
    EVIDENCE_TYPE_DEPLOYMENT: (
        "This is a contract deployment record. It documents where and when "
        "a ProofOfExistence contract was deployed, so evidence records can "
        "reference a verifiable contract address."
    ),
    EVIDENCE_TYPE_GAS_STUDY: (
        "This is a gas study record. It documents the measured on-chain cost "
        "of evidence workflows, taken from actual transaction receipts."
    ),
    EVIDENCE_TYPE_PACKAGE: (
        "This is an evidence package manifest. It lists every file in the "
        "package with its SHA-256 checksum so any modification is detectable."
    ),
}

_VERIFICATION_HINTS = {
    EVIDENCE_TYPE_SINGLE_FILE: (
        "Recompute the file's SHA-256 (shasum -a 256 <file>) and compare it "
        "with file_hash; then run: python -m proof_client.verify_file <file>"
    ),
    EVIDENCE_TYPE_IPFS: (
        "Verify the file hash locally, then run: "
        "python -m proof_client.verify_ipfs --hash <file_hash>"
    ),
    EVIDENCE_TYPE_ENCRYPTED_IPFS: (
        "Verify plaintext and ciphertext hashes, then run: "
        "python -m proof_client.verify_encrypted_ipfs --hash <file_hash>"
    ),
    EVIDENCE_TYPE_MERKLE_BATCH: (
        "Verify any member file with its proof: python -m "
        "proof_client.verify_merkle_proof --file <file> --proof <proof.json> "
        "--chain"
    ),
    EVIDENCE_TYPE_MERKLE_PROOF: (
        "Run: python -m proof_client.verify_merkle_proof --file <file> "
        "--proof <this proof.json> [--chain]"
    ),
    EVIDENCE_TYPE_DEPLOYMENT: (
        "Open the recorded explorer_url, or query the transaction and "
        "contract code via any RPC node for the recorded chain_id"
    ),
    EVIDENCE_TYPE_GAS_STUDY: (
        "Cross-check each transaction_hash on the network's block explorer; "
        "gas_used and fees come from the receipts"
    ),
    EVIDENCE_TYPE_PACKAGE: (
        "Run: python -m proof_client.verify_package <package.zip> to check "
        "every file against manifest.json"
    ),
}


# ── Public API ────────────────────────────────────────────────────


def explain_evidence(data: dict) -> dict:
    """Build a structured, human-readable explanation of an evidence dict."""
    evidence_type = classify_evidence(data)
    if not evidence_type:
        return {
            "evidence_type": "",
            "title": "Unrecognised Evidence",
            "summary": (
                "This JSON object could not be classified as any supported "
                "evidence type."
            ),
            "facts": [],
            "proves": [],
            "does_not_prove": [],
            "verification_hint": "",
            "explanation_text": (
                "Unrecognised evidence: this JSON object could not be "
                "classified as any supported evidence type."
            ),
        }

    boundary = proof_boundary(evidence_type)
    facts = _FACT_BUILDERS[evidence_type](data)
    if is_legacy(data):
        facts.append(
            f"Evidence model: {LEGACY_MODEL_LABEL} (created before "
            "Evidence Model v1.0)"
        )
    else:
        facts.append(
            f"Evidence model: v{data.get('evidence_model_version', '1.0')}"
        )

    result = {
        "evidence_type": evidence_type,
        "title": EVIDENCE_TYPE_TITLES[evidence_type],
        "summary": _SUMMARIES[evidence_type],
        "facts": facts,
        "proves": boundary["proves"],
        "does_not_prove": boundary["does_not_prove"],
        "verification_hint": _VERIFICATION_HINTS[evidence_type],
    }
    result["explanation_text"] = render_text(result)
    return result


def render_text(explanation: dict) -> str:
    """Render an explanation dict as plain text."""
    lines = [explanation["title"], "=" * len(explanation["title"]), ""]
    lines.append(explanation["summary"])
    lines.append("")
    lines.append("Key facts:")
    for fact in explanation["facts"]:
        lines.append(f"  - {fact}")
    lines.append("")
    lines.append("This evidence proves:")
    for i, item in enumerate(explanation["proves"], 1):
        lines.append(f"  {i}. {item}")
    lines.append("")
    lines.append("This evidence does not prove:")
    for i, item in enumerate(explanation["does_not_prove"], 1):
        lines.append(f"  {i}. {item}")
    if explanation.get("verification_hint"):
        lines.append("")
        lines.append(f"How to verify: {explanation['verification_hint']}")
    return "\n".join(lines)


def explain_file(path: Path) -> dict:
    """Load an evidence JSON file and explain it."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return explain_evidence(data)


# ── CLI ───────────────────────────────────────────────────────────


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("Usage: python -m proof_client.evidence_explainer <evidence.json>",
              file=sys.stderr)
        return 2

    path = Path(argv[0])
    if not path.exists():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 2
    try:
        explanation = explain_file(path)
    except json.JSONDecodeError as exc:
        print(f"Error: {path} is not valid JSON: {exc}", file=sys.stderr)
        return 2

    print(explanation["explanation_text"])
    return 0 if explanation["evidence_type"] else 1


if __name__ == "__main__":
    sys.exit(main())
