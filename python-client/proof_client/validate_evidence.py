"""
validate_evidence.py — CLI for Evidence Schema v1.0 validation (Stage 14)

Validates any evidence JSON file against Evidence Schema v1.0. The evidence
type is auto-detected (single-file / IPFS / encrypted-IPFS records, batch
evidence, Merkle proofs, deployment records, gas studies, package manifests).

Usage:
  python -m proof_client.validate_evidence evidence.json
  python -m proof_client.validate_evidence batch_evidence.json deployment_record.json
  python -m proof_client.validate_evidence --json evidence.json

Exit codes:
  0 — all inputs valid
  1 — at least one input invalid
  2 — usage / file error
"""

import argparse
import json
import sys
from pathlib import Path

from proof_client.evidence_validator import validate_any


def validate_file(path: Path) -> dict:
    """Load a JSON file and validate it; returns the result dict."""
    data = json.loads(path.read_text(encoding="utf-8"))
    result = validate_any(data)
    result["file"] = str(path)
    return result


def print_result(result: dict) -> None:
    """Print one validation result in human-readable form."""
    verdict = "VALID" if result["status"] == "valid" else "INVALID"
    icon = "✅" if result["status"] == "valid" else "❌"
    print(f"\n{icon} Evidence validation result: {verdict}")
    if result.get("file"):
        print(f"   File:           {result['file']}")
    print(f"   Schema version: {result['schema_version']}")
    print(f"   Evidence type:  {result['evidence_type'] or 'unknown'}")
    print(f"   Warnings: {len(result['warnings'])}")
    print(f"   Errors:   {len(result['errors'])}")
    if result["errors"]:
        print("   Errors:")
        for err in result["errors"]:
            print(f"   - {err}")
    if result["warnings"]:
        print("   Warnings:")
        for warn in result["warnings"]:
            print(f"   - {warn}")


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m proof_client.validate_evidence",
        description="Validate evidence JSON files against Evidence Schema v1.0.",
    )
    parser.add_argument("files", nargs="+", help="Evidence JSON file(s) to validate")
    parser.add_argument("--json", action="store_true",
                        help="Print machine-readable JSON results")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = _parse_args(argv)

    results = []
    for name in args.files:
        path = Path(name)
        if not path.exists():
            print(f"Error: file not found: {path}", file=sys.stderr)
            return 2
        try:
            results.append(validate_file(path))
        except json.JSONDecodeError as exc:
            print(f"Error: {path} is not valid JSON: {exc}", file=sys.stderr)
            return 2

    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for result in results:
            print_result(result)

    return 0 if all(r["status"] == "valid" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
