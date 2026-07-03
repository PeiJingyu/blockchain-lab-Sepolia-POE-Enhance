"""
app_health.py — System health checks / `poe-app doctor` (Stage 15)

Runs a battery of environment checks and grades overall readiness:

    NOT_READY              core pieces missing (app importable, db, networks)
    READY_FOR_LOCAL_USE    hashing, evidence browsing, validation work
    READY_FOR_CHAIN_READ   + RPC URL configured (verify against chain)
    READY_FOR_CHAIN_WRITE  + private key + contract address (register)
    READY_FOR_DEPLOYMENT   + Foundry artifact present (deploy contracts)

By default no network traffic is generated; pass check_rpc=True to also
probe RPC reachability and chain-id agreement.

SECURITY: check details never include secret values — only whether a
value is configured.
"""

import importlib
import importlib.util
import os
import sqlite3
import sys

from proof_client.app_paths import get_app_home
from proof_client.version import APP_VERSION

STATUS_OK = "ok"
STATUS_WARN = "warn"
STATUS_FAIL = "fail"

READINESS_LEVELS = (
    "NOT_READY",
    "READY_FOR_LOCAL_USE",
    "READY_FOR_CHAIN_READ",
    "READY_FOR_CHAIN_WRITE",
    "READY_FOR_DEPLOYMENT",
)

_MIN_PYTHON = (3, 11)


def _check(name: str, status: str, detail: str = "") -> dict:
    return {"name": name, "status": status, "detail": detail}


def run_doctor(check_rpc: bool = False) -> dict:
    """Run all health checks.

    Returns {
        "app_version": str,
        "checks": [{"name", "status", "detail"}, ...],
        "readiness": <one of READINESS_LEVELS>,
        "warnings": int, "failures": int,
    }
    """
    from proof_client import config as _cfg

    checks: list[dict] = []

    # ── Core environment ───────────────────────────────────────────
    py_ok = sys.version_info >= _MIN_PYTHON
    checks.append(_check(
        "Python version",
        STATUS_OK if py_ok else STATUS_FAIL,
        f"{sys.version_info.major}.{sys.version_info.minor}"
        + ("" if py_ok else f" (need >= {_MIN_PYTHON[0]}.{_MIN_PYTHON[1]})"),
    ))

    missing_pkgs = [
        pkg for pkg in ("fastapi", "uvicorn", "web3", "jinja2", "reportlab")
        if importlib.util.find_spec(pkg) is None
    ]
    checks.append(_check(
        "Required packages",
        STATUS_OK if not missing_pkgs else STATUS_FAIL,
        "all installed" if not missing_pkgs else f"missing: {', '.join(missing_pkgs)}",
    ))

    home = get_app_home()
    checks.append(_check(
        "App home",
        STATUS_OK if home.is_dir() else STATUS_WARN,
        str(home) if home.is_dir() else f"{home} does not exist (run `poe-app init`)",
    ))

    db_ok = False
    try:
        conn = sqlite3.connect(str(_cfg.DB_PATH))
        conn.execute("SELECT 1")
        conn.close()
        db_ok = True
        checks.append(_check("SQLite database", STATUS_OK, str(_cfg.DB_PATH)))
    except sqlite3.Error as exc:
        checks.append(_check("SQLite database", STATUS_FAIL, str(exc)))

    # ── Network configuration ──────────────────────────────────────
    from proof_client.network_config import NETWORKS_DIR

    networks_ok = NETWORKS_DIR.is_dir() and any(NETWORKS_DIR.glob("*.json"))
    checks.append(_check(
        "Networks directory",
        STATUS_OK if networks_ok else STATUS_FAIL,
        str(NETWORKS_DIR) if networks_ok else f"no network configs in {NETWORKS_DIR}",
    ))

    net_cfg = None
    rpc_configured = False
    contract_configured = False
    default_key = os.getenv("DEFAULT_NETWORK", "sepolia")
    try:
        from proof_client.network_config import load_network_config

        net_cfg = load_network_config(default_key)
        checks.append(_check(
            "Default network",
            STATUS_OK,
            f"{net_cfg.network_key} (chain {net_cfg.chain_id})",
        ))
    except ValueError as exc:
        checks.append(_check("Default network", STATUS_FAIL, str(exc)))

    if net_cfg is not None:
        rpc_configured = bool(net_cfg.rpc_url)
        checks.append(_check(
            "RPC URL",
            STATUS_OK if rpc_configured else STATUS_WARN,
            f"{net_cfg.rpc_url_env_key} "
            + ("configured" if rpc_configured else "not configured"),
        ))
        contract_configured = bool(net_cfg.contract_address)
        checks.append(_check(
            "Contract address",
            STATUS_OK if contract_configured else STATUS_WARN,
            f"{net_cfg.contract_address_env_key} "
            + ("configured" if contract_configured else "not configured"),
        ))

        if check_rpc and rpc_configured:
            try:
                from web3 import Web3

                w3 = Web3(Web3.HTTPProvider(net_cfg.rpc_url,
                                            request_kwargs={"timeout": 10}))
                chain_id = w3.eth.chain_id
                if chain_id == net_cfg.chain_id:
                    checks.append(_check(
                        "RPC reachable / chain ID", STATUS_OK,
                        f"chain ID matches: {chain_id}",
                    ))
                else:
                    checks.append(_check(
                        "RPC reachable / chain ID", STATUS_FAIL,
                        f"expected {net_cfg.chain_id}, got {chain_id}",
                    ))
            except Exception as exc:
                checks.append(_check(
                    "RPC reachable / chain ID", STATUS_FAIL,
                    f"RPC not reachable: {exc.__class__.__name__}",
                ))

    # ── Wallet ─────────────────────────────────────────────────────
    key_configured = bool(os.getenv("PRIVATE_KEY", ""))
    wallet_ok = False
    if not key_configured:
        checks.append(_check(
            "Private key", STATUS_WARN,
            "PRIVATE_KEY not configured (on-chain registration disabled)",
        ))
    else:
        try:
            from eth_account import Account

            acct = Account.from_key(os.environ["PRIVATE_KEY"])
            wallet_ok = True
            checks.append(_check(
                "Private key / wallet", STATUS_OK,
                f"wallet address derivable: {acct.address[:10]}…",
            ))
        except Exception:
            checks.append(_check(
                "Private key / wallet", STATUS_FAIL,
                "PRIVATE_KEY set but wallet address could not be derived",
            ))

    # ── Optional integrations ──────────────────────────────────────
    ipfs_provider = os.getenv("IPFS_PROVIDER", "mock")
    if ipfs_provider == "mock":
        checks.append(_check("IPFS provider", STATUS_OK, "mock (local content store)"))
    elif os.getenv("PINATA_JWT", ""):
        checks.append(_check("IPFS provider", STATUS_OK, f"{ipfs_provider}, token configured"))
    else:
        checks.append(_check(
            "IPFS provider", STATUS_WARN,
            f"{ipfs_provider} selected but PINATA_JWT not configured",
        ))

    pdf_ok = importlib.util.find_spec("reportlab") is not None
    checks.append(_check(
        "PDF generation",
        STATUS_OK if pdf_ok else STATUS_WARN,
        "reportlab available" if pdf_ok else "reportlab not installed",
    ))

    from proof_client.deploy_contract import resolve_artifact_path

    artifact = resolve_artifact_path()
    artifact_ok = artifact.is_file()
    checks.append(_check(
        "Foundry artifact",
        STATUS_OK if artifact_ok else STATUS_WARN,
        str(artifact) if artifact_ok
        else f"not found: {artifact} (run `forge build` to enable deployment)",
    ))

    # ── Application layer ──────────────────────────────────────────
    api_ok = False
    try:
        importlib.import_module("api.main")
        api_ok = True
        checks.append(_check("FastAPI app importable", STATUS_OK, "api.main:app"))
    except Exception as exc:
        checks.append(_check(
            "FastAPI app importable", STATUS_FAIL, f"{exc.__class__.__name__}: {exc}"
        ))

    docs_dir = _cfg.PROJECT_ROOT.parent / "docs"
    model_doc = docs_dir / "evidence_model_v1.md"
    checks.append(_check(
        "Evidence model docs",
        STATUS_OK if model_doc.is_file() else STATUS_WARN,
        str(model_doc) if model_doc.is_file() else f"not found: {model_doc}",
    ))

    # ── Readiness grading ──────────────────────────────────────────
    failures = sum(1 for c in checks if c["status"] == STATUS_FAIL)
    warnings = sum(1 for c in checks if c["status"] == STATUS_WARN)

    core_ok = py_ok and not missing_pkgs and db_ok and networks_ok and api_ok
    if not core_ok or failures:
        readiness = "NOT_READY"
    elif not rpc_configured:
        readiness = "READY_FOR_LOCAL_USE"
    elif not (wallet_ok and contract_configured):
        readiness = "READY_FOR_CHAIN_READ"
    elif not artifact_ok:
        readiness = "READY_FOR_CHAIN_WRITE"
    else:
        readiness = "READY_FOR_DEPLOYMENT"

    return {
        "app_version": APP_VERSION,
        "checks": checks,
        "readiness": readiness,
        "warnings": warnings,
        "failures": failures,
    }
