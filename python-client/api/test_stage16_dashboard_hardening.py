"""
test_stage16_dashboard_hardening.py — Stage 16 dashboard release hardening

Tests:
  1. Every dashboard page returns 200 and renders HTML
  2. Navbar links all resolve
  3. Local-only notice and version are visible
  4. Confirmation checkboxes present on transaction-broadcasting forms
  5. No secret values rendered (settings and everywhere else)
  6. Error surfaces carry no tracebacks

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m api.test_stage16_dashboard_hardening
"""

import os
import re
import sys
import tempfile
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

# ── Test-isolation setup (must run before any app import) ──────────

_TMP = Path(tempfile.mkdtemp(prefix="stage16_dash_"))
os.environ["POE_APP_HOME"] = str(_TMP / "poe-home")

_SENTINEL_KEY = "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"
_SENTINEL_RPC = "https://rpc.example.invalid/v3/supersecrettoken1234567890"
os.environ["PRIVATE_KEY"] = _SENTINEL_KEY
os.environ["SEPOLIA_RPC_URL"] = _SENTINEL_RPC

import proof_client.config as config  # noqa: E402
import proof_client.evidence_repository as repo  # noqa: E402
import proof_client.evidence_store as store  # noqa: E402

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
    print(f"  🖥️  {title}")
    print(f"{'━'*60}")


# ══════════════════════════════════════════════════════════════════
# 1. Page availability
# ══════════════════════════════════════════════════════════════════

_PAGES = [
    "/",
    "/dashboard/hash",
    "/dashboard/register",
    "/dashboard/verify",
    "/dashboard/verify-merkle",
    "/dashboard/evidence",
    "/dashboard/evidence-model",
    "/dashboard/verification-standard",
    "/dashboard/batches",
    "/dashboard/packages",
    "/dashboard/deploy",
    "/dashboard/deployments",
    "/dashboard/gas-study",
    "/dashboard/gas-studies",
    "/dashboard/system",
    "/dashboard/settings",
    "/dashboard/backup",
    "/dashboard/about",
]


def test_pages():
    section("Dashboard Pages Return 200")

    for i, page in enumerate(_PAGES, start=1):
        r = client.get(page)
        html = "text/html" in r.headers.get("content-type", "")
        check(f"T{i:02d} GET {page} → 200 HTML",
              r.status_code == 200 and html, str(r.status_code))


# ══════════════════════════════════════════════════════════════════
# 2. Navigation links resolve
# ══════════════════════════════════════════════════════════════════


def test_navigation():
    section("Navigation Links Resolve")

    html = client.get("/").text
    links = sorted(set(re.findall(r'href="(/dashboard/[a-z\-]+)"', html)))
    check("T19 home page exposes dashboard links", len(links) >= 8,
          str(len(links)))

    broken = []
    for link in links:
        if client.get(link).status_code != 200:
            broken.append(link)
    check("T20 all navbar dashboard links → 200", not broken,
          ", ".join(broken))
    check("T21 footer links to About", "/dashboard/about" in html)
    check("T22 footer links to API docs", "/docs" in html)


# ══════════════════════════════════════════════════════════════════
# 3. Local-only notice + version visibility
# ══════════════════════════════════════════════════════════════════


def test_notices():
    section("Local-Only Notice and Version")

    home = client.get("/").text
    check("T23 local-only notice on home page",
          "local use only" in home and "127.0.0.1" in home)

    # The base template renders the notice on every page.
    missing = [p for p in ("/dashboard/register", "/dashboard/settings",
                           "/dashboard/system")
               if "local use only" not in client.get(p).text]
    check("T24 notice present on other pages", not missing,
          ", ".join(missing))

    about = client.get("/dashboard/about").text
    check("T25 about page shows app version", f"v{APP_VERSION}" in about)
    check("T26 about page shows evidence model version",
          "Evidence Model v1.0" in about)

    system = client.get("/dashboard/system").text
    check("T27 system page shows app version", f"v{APP_VERSION}" in system)

    register = client.get("/dashboard/register").text
    check("T28 register page has network selector",
          'name="network"' in register)


# ══════════════════════════════════════════════════════════════════
# 4. Confirmation checkboxes
# ══════════════════════════════════════════════════════════════════


def test_confirmations():
    section("Confirmation Checkboxes")

    register = client.get("/dashboard/register").text
    check("T29 register form has confirm checkbox",
          'name="confirm"' in register)
    check("T30 register confirm mentions transaction",
          "transaction" in register.lower())

    deploy = client.get("/dashboard/deploy").text
    check("T31 deploy form has confirm checkbox", 'name="confirm"' in deploy)

    # Restore confirm checkbox appears per backup row — create one first.
    client.post("/system/backup")
    backup = client.get("/dashboard/backup").text
    check("T32 backup page has restore confirm checkbox",
          'name="confirm"' in backup)

    # Server-side enforcement: register without confirm → error page.
    r = client.post(
        "/dashboard/register",
        files={"file": ("f.txt", b"x", "application/octet-stream")},
        data={"mode": "normal"},
    )
    check("T33 register without confirm rejected",
          r.status_code in (200, 400), str(r.status_code))
    check("T34 page demands confirmation",
          "confirmation" in r.text.lower())
    check("T35 no transaction result rendered", "tx_hash" not in r.text)


# ══════════════════════════════════════════════════════════════════
# 5. No secrets rendered
# ══════════════════════════════════════════════════════════════════


def test_no_secrets():
    section("No Secrets Rendered")

    leaked_key = [p for p in _PAGES if _SENTINEL_KEY in client.get(p).text]
    check("T36 private key value on no page", not leaked_key,
          ", ".join(leaked_key))

    leaked_rpc = [p for p in _PAGES
                  if "supersecrettoken" in client.get(p).text]
    check("T37 RPC credential on no page", not leaked_rpc,
          ", ".join(leaked_rpc))

    settings = client.get("/dashboard/settings").text
    check("T38 settings shows configured badge, not key",
          ("yes" in settings or "no" in settings)
          and _SENTINEL_KEY not in settings)
    check("T39 settings states secrets are never displayed",
          "never displays secret" in settings)
    check("T40 settings shows env var NAMES only",
          "SEPOLIA_RPC_URL" in settings
          and "supersecrettoken" not in settings)


# ══════════════════════════════════════════════════════════════════
# 6. Error surfaces
# ══════════════════════════════════════════════════════════════════


def test_error_surfaces():
    section("Error Surfaces")

    r = client.get("/dashboard/evidence/0x" + "ff" * 32)
    check("T41 unknown evidence renders a page (no 500)",
          r.status_code in (200, 404), str(r.status_code))
    check("T42 no traceback leaked", "Traceback" not in r.text)

    r = client.get("/dashboard/batches/nonexistent_batch_id")
    check("T43 unknown batch renders a page (no 500)",
          r.status_code in (200, 404), str(r.status_code))
    check("T44 no traceback leaked", "Traceback" not in r.text)

    r = client.post(
        "/dashboard/register",
        files={"file": ("f.txt", b"x", "application/octet-stream")},
        data={"mode": "bogus_mode", "confirm": "1"},
    )
    check("T45 invalid mode renders error page",
          r.status_code in (200, 400), str(r.status_code))
    check("T46 invalid mode page has no traceback",
          "Traceback" not in r.text)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 16 Test Suite — Dashboard Release Hardening       ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_pages()
    test_navigation()
    test_notices()
    test_confirmations()
    test_no_secrets()
    test_error_surfaces()

    total = _passed + _failed
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print(f"║  📊 Results: {_passed}/{total} passed, {_failed} failed")
    print("╚══════════════════════════════════════════════════════════╝")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
