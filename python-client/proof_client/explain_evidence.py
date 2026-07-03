"""
explain_evidence.py — CLI alias for the evidence explainer (Stage 14)

Usage:
  python -m proof_client.explain_evidence evidence.json

Equivalent to:
  python -m proof_client.evidence_explainer evidence.json
"""

import sys

from proof_client.evidence_explainer import main

if __name__ == "__main__":
    sys.exit(main())
