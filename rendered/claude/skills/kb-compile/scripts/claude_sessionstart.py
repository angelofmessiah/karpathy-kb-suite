#!/usr/bin/env python3
"""Skill-local wrapper for the Claude SessionStart hook."""

from __future__ import annotations

import sys
from pathlib import Path


def _add_package_root() -> None:
    this_file = Path(__file__).resolve()
    candidates = [
        this_file.parent.parent / "lib",
        this_file.parents[3] / "shared" / "python",
    ]
    for candidate in candidates:
        if candidate.exists():
            sys.path.insert(0, str(candidate))
            return
    raise RuntimeError("Unable to locate the karpathy_kb_suite package.")


def main() -> int:
    _add_package_root()
    from karpathy_kb_suite.hook_context import main as package_main

    return package_main(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
