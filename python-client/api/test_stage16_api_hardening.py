"""
test_stage16_api_hardening.py — Stage 16 API release hardening tests

Tests:
  1. Key endpoints return 200
  2. Unified error envelope on 4xx (HTTPException + validation)
  3. Transaction-broadcasting endpoints require confirm=true
  4. No secret values in any inspected response
  5. OpenAPI docs available

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m api.test_stage16_api_hardening
"""

import hashlib
import os
import sys
import tempfile
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

# ── Test-isolation setup (must run before any app import) ──────────

_TMP = Path(tempfile.mkdtemp(prefix="stage16_api_"))
os.environ["POE_APP_HOME"] = str(_TMP / "poe-home")

# Sentinels: if any of these appear in a response body, a secret leaked.
_SENTINEL_KEY = "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"
_SENTINEL_RPC = "https://rpc.example.invalid/v3/supersecrettoken1234567890"
os.environ["PRIVATE_KEY"] = _SENTINEL_KEY
os.environ["SEPOLIA_RPC_URL"] = _SENTINEL_RPC

import proof_client.config as config  # noqa: E402
import proof_client.evidence_repository as repo  # noqa: E402
import proof_client.evidence_store as store  # noqa: E402
import proof_client.register_file as register_mod  # noqa: E402

config.UPLOADS_DIR = _TMP / "uploads"
config.API_TEMP_DIR = _TMP / "api_tmp"
config.PACKAGES_DIR = _TMP / "packages"
config.EVIDENCE_DIR = _TMP / "evidence"
for _d in (config.UPLOADS_DIR, config.API_TEMP_DIR, config.PACKAGES_DIR,
           config.EVIDENCE_DIR):
    _d.mkdir(parents=True, exist_ok=True)
repo.DB_PATH = _TMP / "evidence.db"
store.EVIDENCE_DIR = config.EVIDENCE_DIR

from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402
from proof_client.version import APP_VERSION  # noqa: E402

client = TestClient(app, raise_server_exceptions=False)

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
    print(f"  🔧 {title}")
    print(f"{'━'*60}")


def _upload(name: str, content: bytes):
    return {"file": (name, content, "application/octet-stream")}


_MOCK_TX = {
    "tx_hash": "dd" * 32,
    "block_number": 777,
    "gas_used": 25000,
    "status": "success",
    "contract_address": "",
    "network_key": None,
}


def _install_register_mock():
    register_mod.register_hash = lambda fh, uri, network_key=None: dict(_MOCK_TX)
    register_mod.get_address = (
        lambda: "0x000000000000000000000000000000000000dEaD")


# ══════════════════════════════════════════════════════════════════
# 1. Key endpoints return 200
# ══════════════════════════════════════════════════════════════════

_GET_ENDPOINTS = [
    "/health",
    "/version",
    "/system/status",
    "/system/version",
    "/system/paths",
    "/system/doctor",
    "/system/backups",
    "/networks",
    "/networks/current",
    "/evidence-model",
    "/evidence-model/schema",
    "/evidence-model/verification-standard",
    "/evidence-model/proof-boundaries",
    "/evidence/files",
    "/deployments",
    "/gas/studies",
    "/batches",
    "/packages",
]


def test_endpoints_available():
    section("Key Endpoints Return 200")

    for i, ep in enumerate(_GET_ENDPOINTS, start=1):
        r = client.get(ep)
        check(f"T{i:02d} GET {ep} → 200", r.status_code == 200,
              str(r.status_code))


# ══════════════════════════════════════════════════════════════════
# 2. Unified error envelope
# ══════════════════════════════════════════════════════════════════


def test_error_envelope():
    section("Unified Error Envelope")

    r = client.get("/networks/unknown_xyz")
    j = r.json()
    check("T19 unknown network → 404", r.status_code == 404)
    check("T20 404 envelope has status=error", j.get("status") == "error")
    check("T21 404 envelope has message", bool(j.get("message")))

    r = client.post("/register/file")  # missing file → validation error
    j = r.json()
    check("T22 validation error → 422", r.status_code == 422)
    check("T23 422 envelope has status=error", j.get("status") == "error")
    check("T24 422 envelope has message", bool(j.get("message")))

    r = client.get("/packages/evil..zip")
    check("T25 unsafe package name → 400 with envelope",
          r.status_code == 400 and r.json().get("status") == "error")


# ══════════════════════════════════════════════════════════════════
# 3. Broadcasting requires confirmation
# ══════════════════════════════════════════════════════════════════


def test_confirmation_required():
    section("Broadcast Confirmation Guards")
    _install_register_mock()
    content = b"stage 16 confirm guard"

    # register/file without confirm → 400, no broadcast
    r = client.post("/register/file", files=_upload("f.txt", content))
    j = r.json()
    check("T26 /register/file without confirm → 400", r.status_code == 400,
          str(r.status_code))
    check("T27 error envelope used", j.get("status") == "error")
    check("T28 message names confirm", "confirm" in j.get("message", "").lower())

    r = client.post("/register/file/ipfs", files=_upload("f2.txt", content),
                    data={"ipfs_provider": "mock"})
    check("T29 /register/file/ipfs without confirm → 400",
          r.status_code == 400)

    r = client.post("/register/file/encrypted-ipfs",
                    files=_upload("f3.txt", content),
                    data={"password": "pw", "ipfs_provider": "mock"})
    check("T30 /register/file/encrypted-ipfs without confirm → 400",
          r.status_code == 400)

    # confirm=false explicitly → still 400
    r = client.post("/register/file", files=_upload("f4.txt", content),
                    data={"confirm": "false"})
    check("T31 explicit confirm=false → 400", r.status_code == 400)

    # confirm=true → 200 (with mocked chain seam)
    r = client.post("/register/file", files=_upload("f5.txt", content),
                    data={"confirm": "true"})
    j = r.json()
    check("T32 confirm=true → 200", r.status_code == 200, str(r.status_code))
    check("T33 registration executed", j.get("status") == "ok")
    expected = "0x" + hashlib.sha256(content).hexdigest()
    check("T34 returns file hash", j.get("file_hash") == expected)

    # deployment guard (Stage 13, still enforced)
    r = client.post("/deployments/deploy",
                    json={"network": "anvil", "confirm": False,
                          "dry_run": False})
    check("T35 deploy without confirm → 400", r.status_code == 400)

    # restore guard (Stage 15, still enforced)
    r = client.post("/system/restore",
                    json={"backup_name": "poe_backup_x.zip",
                          "confirm": False})
    check("T36 restore without confirm → 400", r.status_code == 400)


# ══════════════════════════════════════════════════════════════════
# 4. No secrets in responses
# ══════════════════════════════════════════════════════════════════


def test_no_secret_exposure():
    section("No Secrets in Responses")

    inspected = [
        "/system/status", "/system/version", "/system/paths",
        "/system/doctor", "/networks", "/networks/current",
        "/evidence-model", "/health", "/version", "/openapi.json",
    ]
    leaked_key = [ep for ep in inspected
                  if _SENTINEL_KEY in client.get(ep).text]
    leaked_rpc = [ep for ep in inspected
                  if "supersecrettoken" in client.get(ep).text]
    check("T37 private key value in no response", not leaked_key,
          ", ".join(leaked_key))
    check("T38 RPC URL credential in no response", not leaked_rpc,
          ", ".join(leaked_rpc))

    r = client.get("/system/status")
    j = r.json()
    check("T39 status returns app version", j.get("app_version") == APP_VERSION)
    check("T40 status carries local-only notice",
          "127.0.0.1" in j.get("local_only_notice", ""))

    r = client.get("/system/version")
    j = r.json()
    check("T41 /system/version app_version", j.get("app_version") == APP_VERSION)
    check("T42 /system/version model fields",
          j.get("evidence_model_version") == "1.0"
          and j.get("schema_version") == "1.0"
          and j.get("verification_standard_version") == "1.0")

    # Encrypted registration never echoes the password
    _install_register_mock()
    password = "sup3r-s3cret-p4ss"
    r = client.post("/register/file/encrypted-ipfs",
                    files=_upload("s.txt", b"secret doc"),
                    data={"password": password, "ipfs_provider": "mock",
                          "confirm": "true"})
    check("T43 encrypted register succeeds", r.status_code == 200,
          str(r.status_code))
    check("T44 password not in response body", password not in r.text)


# ══════════════════════════════════════════════════════════════════
# 5. OpenAPI docs
# ══════════════════════════════════════════════════════════════════


def test_docs():
    section("OpenAPI Documentation")

    r = client.get("/docs")
    check("T45 /docs → 200", r.status_code == 200)
    check("T46 /docs serves swagger UI", "swagger" in r.text.lower())

    r = client.get("/openapi.json")
    check("T47 /openapi.json → 200", r.status_code == 200)
    spec = r.json()
    check("T48 spec includes register path", "/register/file" in spec["paths"])
    check("T49 spec includes system paths", "/system/status" in spec["paths"])
    check("T50 spec title mentions evidence",
          "Evidence" in spec["info"]["title"])


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 16 Test Suite — API Release Hardening             ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_endpoints_available()
    test_error_envelope()
    test_confirmation_required()
    test_no_secret_exposure()
    test_docs()

    total = _passed + _failed
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print(f"║  📊 Results: {_passed}/{total} passed, {_failed} failed")
    print("╚══════════════════════════════════════════════════════════╝")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
