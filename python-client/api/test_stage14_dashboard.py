"""
test_stage14_dashboard.py — Stage 14 dashboard test suite
(evidence model + verification standard pages)

Tests:
  1. /dashboard/evidence-model page
  2. /dashboard/verification-standard page
  3. /dashboard/evidence/{hash}/explain page
  4. Evidence detail page Stage 14 buttons
  5. Navigation link

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m api.test_stage14_dashboard
"""

import sys
import warnings
from unittest.mock import patch

warnings.filterwarnings("ignore")

from fastapi.testclient import TestClient  # noqa: E402
from api.main import app  # noqa: E402

client = TestClient(app)

# ══════════════════════════════════════════════════════════════════
# Test helpers
# ══════════════════════════════════════════════════════════════════

_passed = 0
_failed = 0


def ok(name: str, detail: str = ""):
    global _passed
    _passed += 1
    suffix = f" → {detail}" if detail else ""
    print(f"  ✅ {name}{suffix}")


def fail(name: str, err: str):
    global _failed
    _failed += 1
    print(f"  ❌ {name} → {err}")


def check(name: str, cond: bool, detail: str = ""):
    if cond:
        ok(name, detail)
    else:
        fail(name, detail or "assertion failed")


def section(title: str):
    print(f"\n{'━'*60}")
    print(f"  🖥  {title}")
    print(f"{'━'*60}")


_HASH = "0x" + "ab" * 32


# ══════════════════════════════════════════════════════════════════
# 1. Evidence model page
# ══════════════════════════════════════════════════════════════════


def test_evidence_model_page():
    section("/dashboard/evidence-model")
    r = client.get("/dashboard/evidence-model")
    check("T01 page returns 200", r.status_code == 200)
    check("T02 renders HTML", "text/html" in r.headers["content-type"])
    check("T03 shows model version", "Evidence Model v1.0" in r.text)
    check("T04 shows proof boundary notice",
          "does not by itself prove copyright" in r.text)
    check("T05 lists single_file type", "single_file" in r.text)
    check("T06 lists encrypted_ipfs type", "encrypted_ipfs" in r.text)
    check("T07 lists merkle_batch type", "merkle_batch" in r.text)
    check("T08 shows what the system proves",
          "What the system proves" in r.text)
    check("T09 shows what the system does not prove",
          "What the system does not prove" in r.text)
    check("T10 links to verification standard",
          "/dashboard/verification-standard" in r.text)
    check("T11 links to JSON API", "/evidence-model" in r.text)


# ══════════════════════════════════════════════════════════════════
# 2. Verification standard page
# ══════════════════════════════════════════════════════════════════


def test_verification_standard_page():
    section("/dashboard/verification-standard")
    r = client.get("/dashboard/verification-standard")
    check("T12 page returns 200", r.status_code == 200)
    check("T13 shows standard version", "Verification Standard v1.0" in r.text)
    check("T14 shows single_file procedure", "single_file" in r.text)
    check("T15 shows deployment procedure", "deployment" in r.text)
    check("T16 shows verification tools",
          "proof_client.verify_file" in r.text)
    check("T17 mentions cross-checking RPC sources",
          "cross-check" in r.text.lower())
    check("T18 links back to evidence model",
          "/dashboard/evidence-model" in r.text)


# ══════════════════════════════════════════════════════════════════
# 3. Explain page
# ══════════════════════════════════════════════════════════════════


def test_explain_page():
    section("/dashboard/evidence/{hash}/explain")

    stored = {
        "file_name": "stored.txt", "file_hash": _HASH, "uri": "poe://s",
        "tx_hash": "aa" * 32, "block_number": 12,
        "network": "Ethereum Sepolia", "chain_id": 11155111,
        "evidence_model_version": "1.0", "evidence_type": "single_file",
    }
    with patch("api.services.get_evidence_by_hash", return_value=stored):
        r = client.get(f"/dashboard/evidence/{_HASH}/explain")
        check("T19 explain page returns 200", r.status_code == 200)
        check("T20 shows evidence title", "Single-file Evidence" in r.text)
        check("T21 shows proves panel", "This evidence proves" in r.text)
        check("T22 shows does-not-prove panel",
              "This evidence does not prove" in r.text)
        check("T23 shows verification hint", "How to verify" in r.text)

    with patch("api.services.get_evidence_by_hash", return_value=None):
        r = client.get(f"/dashboard/evidence/{_HASH}/explain")
        check("T24 unknown hash renders 404 error page",
              r.status_code == 404)

    enc = {
        **stored,
        "is_encrypted": True, "encrypted_ipfs_cid": "bafyenc",
        "encrypted_file_hash": "0x" + "cd" * 32,
        "encryption_algorithm": "AES-256-GCM",
        "evidence_type": "encrypted_ipfs",
    }
    with patch("api.services.get_evidence_by_hash", return_value=enc):
        r = client.get(f"/dashboard/evidence/{_HASH}/explain")
        check("T25 encrypted record explained",
              "Encrypted IPFS Evidence" in r.text)


# ══════════════════════════════════════════════════════════════════
# 4. Evidence detail buttons
# ══════════════════════════════════════════════════════════════════


def test_detail_buttons():
    section("Evidence detail Stage 14 buttons")

    stored = {
        "file_name": "stored.txt", "file_hash": _HASH, "uri": "poe://s",
        "tx_hash": "aa" * 32, "network": "Ethereum Sepolia",
        "chain_id": 11155111, "created_at": "2026-01-01",
    }
    with patch("api.services.get_evidence_by_hash", return_value=stored):
        r = client.get(f"/dashboard/evidence/{_HASH}")
        check("T26 detail page renders", r.status_code == 200)
        check("T27 Explain Evidence button present",
              f"/dashboard/evidence/{_HASH}/explain" in r.text)
        check("T28 Proof Boundary button present",
              "/dashboard/evidence-model" in r.text)


# ══════════════════════════════════════════════════════════════════
# 5. Navigation
# ══════════════════════════════════════════════════════════════════


def test_navigation():
    section("Navigation")
    r = client.get("/")
    check("T29 home renders", r.status_code == 200)
    check("T30 navbar links to evidence model",
          'href="/dashboard/evidence-model"' in r.text)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("=" * 60)
    print("  Stage 14 Dashboard Test Suite")
    print("=" * 60)

    test_evidence_model_page()
    test_verification_standard_page()
    test_explain_page()
    test_detail_buttons()
    test_navigation()

    total = _passed + _failed
    print(f"\n{'=' * 60}")
    print(f"  Stage 14 Dashboard Results: {_passed}/{total} passed, "
          f"{_failed} failed")
    print(f"{'=' * 60}\n")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
