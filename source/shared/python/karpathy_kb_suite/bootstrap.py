"""Bootstrap logic for build-karpathy-kb."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from .compiler import compile_project, current_raw_fingerprints, ensure_kb_layout, initialize_empty_kb, is_kb_current, kb_paths
from .constants import IMPORT_EXCLUDED_PREFIXES, MANAGED_END, MANAGED_START, SUITE_ENV_ROOT
from .documents import discover_project_inputs, find_agent_files, referenced_kb_workflow
from .helpers import ensure_directory, read_text, relative_key, utc_now_iso, write_text
from .install import install_suite


def locate_suite_root(explicit: Path | None = None) -> Path | None:
    from os import environ

    if explicit is not None:
        return explicit.resolve()
    env_value = environ.get(SUITE_ENV_ROOT)
    if env_value:
        return Path(env_value).resolve()

    current = Path(__file__).resolve()
    for ancestor in current.parents:
        if (ancestor / "source" / "suite-manifest.json").exists():
            return ancestor
    return None


def _managed_block(body: str) -> str:
    return f"{MANAGED_START}\n{body.rstrip()}\n{MANAGED_END}\n"


def _upsert_block(path: Path, body: str) -> None:
    block = _managed_block(body)
    if not path.exists():
        write_text(path, block)
        return

    existing = read_text(path)
    if MANAGED_START in existing and MANAGED_END in existing:
        start = existing.index(MANAGED_START)
        end = existing.index(MANAGED_END) + len(MANAGED_END)
        updated = existing[:start].rstrip() + "\n\n" + block
        trailing = existing[end:].lstrip("\n")
        if trailing:
            updated = updated.rstrip() + "\n\n" + trailing
        write_text(path, updated.rstrip() + "\n")
        return

    updated = existing.rstrip() + "\n\n" + block
    write_text(path, updated.rstrip() + "\n")


def _template_text(suite_root: Path, template_name: str) -> str:
    return read_text(suite_root / "source" / "shared" / "templates" / template_name)


def _neutral_agent_path(project_root: Path) -> Path:
    if (project_root / "AGENT.md").exists():
        return project_root / "AGENT.md"
    if (project_root / "AGENTS.md").exists():
        return project_root / "AGENTS.md"
    return project_root / "AGENTS.md"


def _claude_wrapper_path(project_root: Path) -> Path:
    if (project_root / "CLAUDE.md").exists():
        return project_root / "CLAUDE.md"
    if (project_root / ".claude" / "CLAUDE.md").exists():
        return project_root / ".claude" / "CLAUDE.md"
    return project_root / "CLAUDE.md"


def _codex_wrapper_path(project_root: Path) -> Path:
    return project_root / "CODEX.md"


def ensure_agent_wrappers(project_root: Path, suite_root: Path) -> dict[str, str]:
    neutral_path = _neutral_agent_path(project_root)
    claude_path = _claude_wrapper_path(project_root)
    codex_path = _codex_wrapper_path(project_root)

    neutral_body = _template_text(suite_root, "neutral-agent.md.tmpl")
    claude_body = _template_text(suite_root, "claude-wrapper.md.tmpl").replace(
        "{{NEUTRAL_FILE}}", neutral_path.name
    )
    codex_body = _template_text(suite_root, "codex-wrapper.md.tmpl").replace(
        "{{NEUTRAL_FILE}}", neutral_path.name
    )

    _upsert_block(neutral_path, neutral_body)
    _upsert_block(claude_path, claude_body)
    _upsert_block(codex_path, codex_body)
    return {
        "neutral": str(neutral_path),
        "claude": str(claude_path),
        "codex": str(codex_path),
    }


def _workflow_ready(project_root: Path) -> bool:
    paths = kb_paths(project_root)
    required_paths = (
        paths["raw_root"],
        paths["index"],
        paths["recent"],
        paths["state"],
    )
    if not all(path.exists() for path in required_paths):
        return False
    return referenced_kb_workflow(find_agent_files(project_root))


def _excluded_from_import(project_root: Path, path: Path, agent_files: list[Path]) -> bool:
    relative = Path(relative_key(path, project_root))
    if any(relative == prefix or prefix in relative.parents for prefix in IMPORT_EXCLUDED_PREFIXES):
        return True
    return path in agent_files


def _files_identical(a: Path, b: Path) -> bool:
    if not b.exists():
        return False
    if a.stat().st_size != b.stat().st_size:
        return False
    return a.read_bytes() == b.read_bytes()


def _pending_imports(project_root: Path, docs: list[Path], agent_files: list[Path]) -> list[tuple[Path, Path]]:
    pending: list[tuple[Path, Path]] = []
    legacy_root = kb_paths(project_root)["raw_root"] / "imported" / "legacy"
    for path in docs:
        if _excluded_from_import(project_root, path, agent_files):
            continue
        relative = Path(relative_key(path, project_root))
        destination = legacy_root / relative
        if _files_identical(path, destination):
            continue
        pending.append((path, destination))
    return pending


def _copy_imports(imports: list[tuple[Path, Path]]) -> list[str]:
    copied: list[str] = []
    for source, destination in imports:
        ensure_directory(destination.parent)
        destination.write_bytes(source.read_bytes())
        copied.append(str(destination))
    return copied


def run_build(
    project_root: Path,
    *,
    suite_root: Path | None = None,
    claude_home: Path | None = None,
    codex_home: Path | None = None,
    skip_install: bool = False,
) -> dict[str, Any]:
    project_root = project_root.resolve()
    resolved_suite_root = locate_suite_root(suite_root)
    had_doc_dir = (project_root / "doc").exists()
    documents, agent_files = discover_project_inputs(project_root)
    report: dict[str, Any] = {
        "project_root": str(project_root),
        "timestamp": utc_now_iso(),
        "agent_wrappers": {},
        "imported": [],
        "compiled": None,
        "install": None,
        "notes": [],
    }

    ensure_kb_layout(project_root)
    if resolved_suite_root is not None:
        report["agent_wrappers"] = ensure_agent_wrappers(project_root, resolved_suite_root)
    else:
        report["notes"].append("Shared suite root was not available, so wrapper templates were not updated.")

    if not skip_install:
        if resolved_suite_root is None:
            report["notes"].append("Skipped global companion install because the shared suite root was not found.")
        else:
            report["install"] = install_suite(
                resolved_suite_root,
                claude_root=claude_home,
                codex_root=codex_home,
            )

    documents, agent_files = discover_project_inputs(project_root)
    imports = _pending_imports(project_root, documents, agent_files)
    if imports:
        report["imported"] = _copy_imports(imports)

    raw_fingerprints = current_raw_fingerprints(project_root)
    kb_ready = _workflow_ready(project_root)
    current = is_kb_current(project_root)
    had_docs = bool(documents)

    if not had_docs and not had_doc_dir:
        initialize_empty_kb(project_root)
        report["notes"].append("Initialized an empty KB skeleton without compiling.")
        return report

    if report["imported"] or raw_fingerprints:
        if report["imported"] or not kb_ready or not current:
            report["compiled"] = compile_project(project_root)
        elif current:
            report["notes"].append("The project KB was already current.")
    else:
        initialize_empty_kb(project_root)
        report["notes"].append("Created the KB skeleton, but there were no raw sources to compile.")

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bootstrap or adopt a Karpathy KB in the current project.")
    parser.add_argument("--project-root", default=".", help="Project root to bootstrap.")
    parser.add_argument("--suite-root", help="Shared suite root override.")
    parser.add_argument("--claude-home", help="Claude home override for testing.")
    parser.add_argument("--codex-home", help="Codex home override for testing.")
    parser.add_argument("--skip-install", action="store_true", help="Skip global companion installation.")
    args = parser.parse_args(argv)

    report = run_build(
        Path(args.project_root),
        suite_root=Path(args.suite_root).resolve() if args.suite_root else None,
        claude_home=Path(args.claude_home).resolve() if args.claude_home else None,
        codex_home=Path(args.codex_home).resolve() if args.codex_home else None,
        skip_install=args.skip_install,
    )
    import json

    print(json.dumps(report, indent=2))
    return 0

