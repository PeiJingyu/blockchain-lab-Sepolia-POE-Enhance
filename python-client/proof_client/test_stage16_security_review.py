"""
test_stage16_security_review.py — Stage 16 automated security review

Locks in the findings of docs/security_review_v0.16.0.md:
  1. Private key handling is confined to known modules and never printed
  2. Templates never render secret values
  3. .env is git-ignored and untracked
  4. Backups document and enforce secret exclusion
  5. No mainnet network configured by default
  6. Transaction-broadcasting surfaces require confirmation

Usage:
  cd python-client
  PYTHONPATH=. .venv/bin/python -m proof_client.test_stage16_security_review
"""

import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PC_DIR = REPO_ROOT / "python-client"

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
    print(f"  🛡️  {title}")
    print(f"{'━'*60}")


def _py_sources(pkg: str):
    return sorted((PC_DIR / pkg).glob("*.py"))


# ══════════════════════════════════════════════════════════════════
# 1. Private key handling in source
# ══════════════════════════════════════════════════════════════════

# Modules allowed to touch the raw key value (read + sign / derive address;
# none of them output it).
_KEY_USERS = {"wallet.py", "config.py", "deploy_contract.py", "app_health.py"}


def test_private_key_source_scan():
    section("Private Key Source Scan")

    offenders_use = []
    offenders_print = []
    for pkg in ("proof_client", "api"):
        for path in _py_sources(pkg):
            if path.name.startswith("test_"):
                continue
            src = path.read_text()
            # Raw key access outside the allow-list
            if (re.search(r"(from_key|PRIVATE_KEY)\b", src)
                    and path.name not in _KEY_USERS
                    and not _is_doc_only(src)):
                offenders_use.append(f"{pkg}/{path.name}")
            # Printing an interpolated key VALUE (literal strings that merely
            # name PRIVATE_KEY, e.g. the backup exclusion list, are fine).
            for line in src.splitlines():
                if re.search(
                        r"print\(.*(\{[^}]*private_key|getenv\(\s*['\"]PRIVATE_KEY"
                        r"|environ\[\s*['\"]PRIVATE_KEY)",
                        line, re.IGNORECASE):
                    offenders_print.append(f"{pkg}/{path.name}: {line.strip()}")

    check("T01 raw key access confined to wallet/config/deploy",
          not offenders_use, ", ".join(offenders_use))
    check("T02 no source line prints a private key",
          not offenders_print, "; ".join(offenders_print[:3]))


def _is_doc_only(src: str) -> bool:
    """True if PRIVATE_KEY appears only in comments/docstrings, not code."""
    code_lines = []
    for line in src.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        code_lines.append(line)
    code = "\n".join(code_lines)
    # Crude but effective: remove triple-quoted blocks, then look again.
    code = re.sub(r'""".*?"""', "", code, flags=re.DOTALL)
    code = re.sub(r"'''.*?'''", "", code, flags=re.DOTALL)
    # String literals that merely NAME the variable (log messages, excludes)
    code = re.sub(r'"[^"\n]*PRIVATE_KEY[^"\n]*"', '""', code)
    code = re.sub(r"'[^'\n]*PRIVATE_KEY[^'\n]*'", "''", code)
    return "PRIVATE_KEY" not in code and "from_key" not in code


# ══════════════════════════════════════════════════════════════════
# 2. Templates
# ══════════════════════════════════════════════════════════════════


def test_templates():
    section("Dashboard Templates")

    templates = sorted((PC_DIR / "web" / "templates").glob("*.html"))
    check("T03 templates found", len(templates) >= 20, str(len(templates)))

    renders_secret = []
    for path in templates:
        src = path.read_text()
        if re.search(r"\{\{\s*(private_key|PRIVATE_KEY|rpc_url|password)\s*[}|]",
                     src):
            renders_secret.append(path.name)
    check("T04 no template renders private_key/rpc_url/password values",
          not renders_secret, ", ".join(renders_secret))

    settings = (PC_DIR / "web" / "templates" / "settings.html").read_text()
    check("T05 settings page uses configured-flags only",
          "private_key_configured" in settings)
    check("T06 settings page states it never shows secrets",
          "never displays secret" in settings)

    base = (PC_DIR / "web" / "templates" / "base.html").read_text()
    check("T07 base template carries local-only notice",
          "local use only" in base and "127.0.0.1" in base)

    register = (PC_DIR / "web" / "templates" / "register.html").read_text()
    check("T08 register form has confirmation checkbox",
          'name="confirm"' in register)
    deploy = (PC_DIR / "web" / "templates" / "deploy.html").read_text()
    check("T09 deploy form has confirmation checkbox",
          'name="confirm"' in deploy)


# ══════════════════════════════════════════════════════════════════
# 3. Git hygiene
# ══════════════════════════════════════════════════════════════════


def test_git_hygiene():
    section("Git Hygiene")

    tracked = subprocess.run(
        ["git", "ls-files"], cwd=REPO_ROOT, capture_output=True, text=True,
    ).stdout.splitlines()
    env_tracked = [f for f in tracked if f.endswith("/.env") or f == ".env"]
    check("T10 no .env tracked by git", not env_tracked, ", ".join(env_tracked))

    ignored = subprocess.run(
        ["git", "check-ignore", "python-client/.env"],
        cwd=REPO_ROOT, capture_output=True, text=True,
    )
    check("T11 python-client/.env is git-ignored", ignored.returncode == 0)

    key_files = []
    for f in tracked:
        if f.endswith((".md", ".lock", ".png")):
            continue
        path = REPO_ROOT / f
        if not path.is_file():
            continue
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue
        if re.search(
                r"(PRIVATE_KEY|private_key)['\"]?\s*[:=]\s*['\"]?0x[0-9a-fA-F]{64}",
                text):
            key_files.append(f)
    check("T12 no hard-coded 64-hex private key in tracked files",
          not key_files, ", ".join(key_files))


# ══════════════════════════════════════════════════════════════════
# 4. Backup exclusion contract
# ══════════════════════════════════════════════════════════════════


def test_backup_contract():
    section("Backup Exclusion Contract")
    from proof_client.backup_restore import EXCLUDED, INCLUDED_DIRS

    check("T13 backup excludes .env", ".env" in EXCLUDED)
    check("T14 backup excludes PRIVATE_KEY", "PRIVATE_KEY" in EXCLUDED)
    check("T15 backup excludes passwords", "passwords" in EXCLUDED)
    check("T16 backup excludes uploads and tmp",
          "uploads" in EXCLUDED and "tmp" in EXCLUDED)
    check("T17 backup includes only data dirs",
          set(INCLUDED_DIRS) ==
          {"evidence", "packages", "reports", "db", "networks", "config"})


# ══════════════════════════════════════════════════════════════════
# 5. Network configuration defaults
# ══════════════════════════════════════════════════════════════════


def test_network_defaults():
    section("Network Defaults")

    configs = sorted((PC_DIR / "networks").glob("*.json"))
    check("T18 network configs present", len(configs) >= 3, str(len(configs)))

    chain_ids = []
    embedded_urls = []
    for path in configs:
        data = json.loads(path.read_text())
        chain_ids.append(data.get("chain_id"))
        blob = json.dumps(data)
        # RPC endpoints must come from env keys, not embedded credentials.
        if re.search(r"https?://[^\"]*(infura|alchemy)[^\"]*/(v2|v3)/[0-9a-zA-Z]{20,}",
                     blob):
            embedded_urls.append(path.name)
    check("T19 no mainnet (chain id 1) configured by default",
          1 not in chain_ids, str(chain_ids))
    check("T20 all default networks are testnet/local",
          set(chain_ids) <= {11155111, 31337, 84532}, str(chain_ids))
    check("T21 no embedded RPC credentials in network configs",
          not embedded_urls, ", ".join(embedded_urls))


# ══════════════════════════════════════════════════════════════════
# 6. Confirmation surfaces
# ══════════════════════════════════════════════════════════════════


def test_confirmation_surfaces():
    section("Confirmation Surfaces")

    reg_src = (PC_DIR / "api" / "routes_register.py").read_text()
    check("T22 register routes declare confirm form field",
          reg_src.count("confirm: bool = Form(False)") >= 3)
    check("T23 register routes enforce the guard",
          "_require_confirm(confirm)" in reg_src)

    dep_src = (PC_DIR / "api" / "routes_deployment.py").read_text()
    check("T24 deploy route requires confirm", "confirm" in dep_src)

    sys_src = (PC_DIR / "api" / "routes_system.py").read_text()
    check("T25 restore route requires confirm",
          "req.confirm" in sys_src)

    dash_src = (PC_DIR / "api" / "routes_dashboard.py").read_text()
    check("T26 dashboard register enforces confirmation",
          "Confirmation Required" in dash_src)

    cli_src = (PC_DIR / "proof_client" / "app_cli.py").read_text()
    check("T27 CLI restore requires --confirm", "--confirm" in cli_src
          and "args.confirm" in cli_src)

    run_warn = "non-loopback" in cli_src
    check("T28 CLI run warns on non-loopback bind", run_warn)


# ══════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════


def main():
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Stage 16 Test Suite — Security Review                   ║")
    print("╚══════════════════════════════════════════════════════════╝")

    test_private_key_source_scan()
    test_templates()
    test_git_hygiene()
    test_backup_contract()
    test_network_defaults()
    test_confirmation_surfaces()

    total = _passed + _failed
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print(f"║  📊 Results: {_passed}/{total} passed, {_failed} failed")
    print("╚══════════════════════════════════════════════════════════╝")

    if _failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
