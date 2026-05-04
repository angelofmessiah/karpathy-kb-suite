#!/usr/bin/env python3
"""Render Claude and Codex targets for the Karpathy KB suite."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source" / "shared" / "python"))

from karpathy_kb_suite.render import render_suite


if __name__ == "__main__":
    print(json.dumps(render_suite(ROOT), indent=2))
