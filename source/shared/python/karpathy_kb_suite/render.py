"""Render shared skill sources into Claude and Codex target layouts."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from .helpers import ensure_directory, read_text, write_text


def _suite_paths(suite_root: Path) -> dict[str, Path]:
    source_root = suite_root / "source"
    return {
        "suite_root": suite_root,
        "source_root": source_root,
        "manifest": source_root / "suite-manifest.json",
        "skills_root": source_root / "skills",
        "shared_python": source_root / "shared" / "python" / "karpathy_kb_suite",
        "shared_templates": source_root / "shared" / "templates",
        "rendered_root": suite_root / "rendered",
    }


def _load_manifest(suite_root: Path) -> dict[str, Any]:
    manifest = json.loads(read_text(_suite_paths(suite_root)["manifest"]))
    return manifest


def _copy_if_exists(src: Path, dst: Path) -> None:
    if not src.exists():
        return
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        ensure_directory(dst.parent)
        shutil.copy2(src, dst)


def _codex_openai_yaml(meta: dict[str, str], skill_name: str) -> str:
    return (
        'interface:\n'
        f'  display_name: "{meta["display_name"]}"\n'
        f'  short_description: "{meta["short_description"]}"\n'
        f'  default_prompt: "{meta["default_prompt"]}"\n'
        "\n"
        "policy:\n"
        "  allow_implicit_invocation: true\n"
    )


def _claude_frontmatter(skill_name: str, description: str) -> str:
    return (
        "---\n"
        f"name: {skill_name}\n"
        f"description: {description}\n"
        "disable-model-invocation: true\n"
        "shell: powershell\n"
        "---"
    )


def _codex_frontmatter(skill_name: str, description: str) -> str:
    return (
        "---\n"
        f"name: {skill_name}\n"
        f"description: {description}\n"
        "---"
    )


def _render_single_skill(
    suite_root: Path,
    target: str,
    skill_name: str,
    meta: dict[str, str],
) -> Path:
    paths = _suite_paths(suite_root)
    source_skill = paths["skills_root"] / skill_name
    destination = paths["rendered_root"] / target / "skills" / skill_name
    if destination.exists():
        shutil.rmtree(destination)
    ensure_directory(destination)

    body = read_text(source_skill / "SKILL.shared.md").rstrip() + "\n"
    frontmatter = (
        _claude_frontmatter(skill_name, meta["description"])
        if target == "claude"
        else _codex_frontmatter(skill_name, meta["description"])
    )
    write_text(destination / "SKILL.md", frontmatter + "\n\n" + body)

    _copy_if_exists(source_skill / "references", destination / "references")
    _copy_if_exists(source_skill / "scripts", destination / "scripts")
    _copy_if_exists(paths["shared_templates"], destination / "templates")
    _copy_if_exists(paths["shared_python"], destination / "lib" / "karpathy_kb_suite")

    if target == "codex":
        write_text(
            destination / "agents" / "openai.yaml",
            _codex_openai_yaml(
                {
                    "display_name": meta["display_name"],
                    "short_description": meta["short_description"],
                    "default_prompt": meta["default_prompt"],
                },
                skill_name,
            ),
        )

    return destination


def _render_legacy_command(suite_root: Path, meta: dict[str, str]) -> Path:
    paths = _suite_paths(suite_root)
    destination = paths["rendered_root"] / "claude" / "commands" / "kb-compile.md"
    body = read_text(paths["skills_root"] / "kb-compile" / "SKILL.shared.md").rstrip() + "\n"
    frontmatter = _claude_frontmatter("kb-compile", meta["description"])
    write_text(destination, frontmatter + "\n\n" + body)
    return destination


def render_suite(suite_root: Path) -> dict[str, Any]:
    suite_root = suite_root.resolve()
    manifest = _load_manifest(suite_root)
    rendered: dict[str, list[str]] = {"claude": [], "codex": []}
    for skill_name, meta in manifest["skills"].items():
        for target in ("claude", "codex"):
            path = _render_single_skill(suite_root, target, skill_name, meta)
            rendered[target].append(str(path))
    legacy = _render_legacy_command(suite_root, manifest["skills"]["kb-compile"])
    return {
        "suite_name": manifest["suite_name"],
        "version": manifest["version"],
        "rendered": rendered,
        "legacy_command": str(legacy),
    }

