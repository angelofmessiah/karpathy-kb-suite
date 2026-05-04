#!/usr/bin/env python3
"""Skill-local wrapper for kb-compile."""

from __future__ import annotations

import argparse
import json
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


def main(argv: list[str] | None = None) -> int:
    _add_package_root()
    from karpathy_kb_suite.compiler import compile_project

    parser = argparse.ArgumentParser(description="Compile doc/raw into doc/wiki and kb-state.json.")
    parser.add_argument("--project-root", default=".", help="Project root to compile.")
    args = parser.parse_args(argv)

    report = compile_project(Path(args.project_root).resolve())
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
