"""Install rendered skills into Claude and Codex homes."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from .constants import CLAUDE_HOME_ENV, CODEX_HOME_ENV
from .helpers import dump_json, ensure_directory, load_json
from .render import render_suite


def claude_home(default: Path | None = None) -> Path:
    if default is not None:
        return default.resolve()
    from os import environ

    return Path(environ.get(CLAUDE_HOME_ENV, str(Path.home() / ".claude"))).resolve()


def codex_home(default: Path | None = None) -> Path:
    if default is not None:
        return default.resolve()
    from os import environ

    return Path(environ.get(CODEX_HOME_ENV, str(Path.home() / ".codex"))).resolve()


def _sync_tree(src: Path, dst: Path) -> str:
    if dst.exists():
        shutil.rmtree(dst)
    ensure_directory(dst.parent)
    shutil.copytree(src, dst)
    return str(dst)


def _sync_file(src: Path, dst: Path) -> str:
    ensure_directory(dst.parent)
    shutil.copy2(src, dst)
    return str(dst)


def ensure_claude_sessionstart_hook(claude_root: Path) -> bool:
    settings_path = claude_root / "settings.json"
    settings = load_json(settings_path, default={}) or {}
    if not isinstance(settings, dict):
        settings = {}

    hooks = settings.setdefault("hooks", {})
    session_hooks = hooks.setdefault("SessionStart", [])
    command = f'py "{(claude_root / "skills" / "kb-compile" / "scripts" / "claude_sessionstart.py").resolve()}"'
    desired = {
        "matcher": "startup|resume|clear|compact",
        "hooks": [{"type": "command", "command": command}],
    }

    changed = False
    existing_index = None
    for index, entry in enumerate(session_hooks):
        if not isinstance(entry, dict):
            continue
        hook_items = entry.get("hooks", [])
        for hook in hook_items if isinstance(hook_items, list) else []:
            if isinstance(hook, dict) and hook.get("command") == command:
                existing_index = index
                break
        if existing_index is not None:
            break

    if existing_index is None:
        session_hooks.append(desired)
        changed = True
    elif session_hooks[existing_index] != desired:
        session_hooks[existing_index] = desired
        changed = True

    if changed:
        dump_json(settings_path, settings)
    return changed


def install_suite(
    suite_root: Path,
    *,
    claude_root: Path | None = None,
    codex_root: Path | None = None,
) -> dict[str, Any]:
    suite_root = suite_root.resolve()
    rendered_report = render_suite(suite_root)
    actual_claude_home = claude_home(claude_root)
    actual_codex_home = codex_home(codex_root)

    outputs = {
        "claude": [],
        "codex": [],
    }

    rendered_root = suite_root / "rendered"
    for skill_name in ("build-karpathy-kb", "kb-compile"):
        outputs["claude"].append(
            _sync_tree(
                rendered_root / "claude" / "skills" / skill_name,
                actual_claude_home / "skills" / skill_name,
            )
        )
        outputs["codex"].append(
            _sync_tree(
                rendered_root / "codex" / "skills" / skill_name,
                actual_codex_home / "skills" / skill_name,
            )
        )

    outputs["claude"].append(
        _sync_file(
            rendered_root / "claude" / "commands" / "kb-compile.md",
            actual_claude_home / "commands" / "kb-compile.md",
        )
    )
    hook_changed = ensure_claude_sessionstart_hook(actual_claude_home)

    return {
        "rendered": rendered_report,
        "installed": outputs,
        "hook_updated": hook_changed,
        "claude_home": str(actual_claude_home),
        "codex_home": str(actual_codex_home),
    }

