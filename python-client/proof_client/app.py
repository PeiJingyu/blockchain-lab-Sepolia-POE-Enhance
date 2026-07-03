"""
app.py — `python -m proof_client.app` entry point (Stage 15)

Thin wrapper around the poe-app CLI so the application can be started
without installing the package:

    cd python-client
    PYTHONPATH=. .venv/bin/python -m proof_client.app run

With no arguments it defaults to `run`, matching the installed
`poe-app run` experience.
"""

import sys

from proof_client.app_cli import main as cli_main


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        args = ["run"]
    return cli_main(args)


if __name__ == "__main__":
    sys.exit(main())
