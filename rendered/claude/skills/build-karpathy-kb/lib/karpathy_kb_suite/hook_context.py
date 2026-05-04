"""Claude SessionStart hook support for the Karpathy KB suite."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .compiler import is_kb_current, kb_paths
from .helpers import compact_whitespace, load_json, parse_frontmatter, read_text


def sessionstart_context(project_root: Path) -> str:
    paths = kb_paths(project_root)
    recent_path = paths["recent"]
    state = load_json(paths["state"], default={}) or {}
    if not recent_path.exists():
        return "Karpathy KB note: no compiled wiki digest is available yet."
    if not is_kb_current(project_root):
        return "Karpathy KB note: doc/wiki/_recent.md exists, but the compiled wiki is stale or incomplete."

    frontmatter, body = parse_frontmatter(read_text(recent_path))
    body_excerpt = compact_whitespace(body)[:900].strip()
    compiled_at = frontmatter.get("compiled_at") or state.get("compiled_at") or "unknown"
    if not body_excerpt:
        body_excerpt = "The compiled wiki is current, but _recent.md had no summary body."
    return (
        "Karpathy KB digest:\n"
        f"- compiled_at: {compiled_at}\n"
        f"- status: {frontmatter.get('status') or state.get('status') or 'unknown'}\n"
        f"- summary: {body_excerpt}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Emit Claude SessionStart additionalContext.")
    parser.add_argument("--project-root", help="Project root override.")
    args = parser.parse_args(argv)

    payload = {}
    raw_stdin = sys.stdin.read().strip()
    if raw_stdin:
        try:
            payload = json.loads(raw_stdin)
        except json.JSONDecodeError:
            payload = {}

    project_root = Path(args.project_root or payload.get("cwd") or ".").resolve()
    context = sessionstart_context(project_root)
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "SessionStart",
                    "additionalContext": context,
                }
            }
        )
    )
    return 0

