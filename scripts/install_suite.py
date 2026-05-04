#!/usr/bin/env python3
"""Install rendered Claude and Codex skills from the shared suite."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source" / "shared" / "python"))

from karpathy_kb_suite.install import install_suite


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install the Karpathy KB suite into Claude and Codex homes.")
    parser.add_argument("--claude-home", help="Claude home override for testing.")
    parser.add_argument("--codex-home", help="Codex home override for testing.")
    args = parser.parse_args(argv)

    report = install_suite(
        ROOT,
        claude_root=Path(args.claude_home).resolve() if args.claude_home else None,
        codex_root=Path(args.codex_home).resolve() if args.codex_home else None,
    )
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
