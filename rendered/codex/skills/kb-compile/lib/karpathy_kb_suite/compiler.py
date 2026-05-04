"""Compilation logic for the Karpathy KB suite."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from .constants import KB_VERSION
from .documents import ExtractedDocument, extract_document
from .helpers import (
    compact_whitespace,
    dump_json,
    ensure_directory,
    excerpt,
    frontmatter_block,
    load_json,
    page_name_for,
    parse_frontmatter,
    read_text,
    relative_key,
    slugify,
    utc_now_iso,
    write_text,
)


def kb_paths(project_root: Path) -> dict[str, Path]:
    return {
        "doc_root": project_root / "doc",
        "raw_root": project_root / "doc" / "raw",
        "wiki_root": project_root / "doc" / "wiki",
        "pages_root": project_root / "doc" / "wiki" / "pages",
        "index": project_root / "doc" / "wiki" / "_index.md",
        "recent": project_root / "doc" / "wiki" / "_recent.md",
        "meta_root": project_root / "doc" / "meta",
        "state": project_root / "doc" / "meta" / "kb-state.json",
    }


def ensure_kb_layout(project_root: Path) -> dict[str, Path]:
    paths = kb_paths(project_root)
    ensure_directory(paths["raw_root"] / "daily")
    ensure_directory(paths["raw_root"] / "research")
    ensure_directory(paths["raw_root"] / "conversations")
    ensure_directory(paths["raw_root"] / "imported")
    ensure_directory(paths["pages_root"])
    ensure_directory(paths["meta_root"])
    return paths


def collect_raw_source_files(project_root: Path) -> list[Path]:
    raw_root = kb_paths(project_root)["raw_root"]
    if not raw_root.exists():
        return []
    files = [path for path in raw_root.rglob("*") if path.is_file()]
    return sorted(files)


def source_fingerprint(path: Path, project_root: Path) -> dict[str, Any]:
    stats = path.stat()
    return {
        "relative_path": relative_key(path, project_root),
        "size": stats.st_size,
        "mtime_ns": stats.st_mtime_ns,
    }


def current_raw_fingerprints(project_root: Path) -> list[dict[str, Any]]:
    return [source_fingerprint(path, project_root) for path in collect_raw_source_files(project_root)]


def initialize_empty_kb(project_root: Path) -> None:
    paths = ensure_kb_layout(project_root)
    recent_frontmatter = {
        "compiled_at": "null",
        "needs_recompile": False,
        "status": "empty",
    }
    write_text(
        paths["recent"],
        frontmatter_block(recent_frontmatter)
        + "\n\n# Recent KB Activity\n\nNo raw knowledge has been compiled yet.\n",
    )
    write_text(
        paths["index"],
        "# Compiled Wiki Index\n\nNo compiled knowledge pages are available yet.\n",
    )
    dump_json(
        paths["state"],
        {
            "kb_version": KB_VERSION,
            "compiled_at": None,
            "needs_recompile": False,
            "status": "empty",
            "raw_sources": [],
            "pages": [],
        },
    )


def is_kb_current(project_root: Path) -> bool:
    paths = kb_paths(project_root)
    required = (
        paths["raw_root"],
        paths["index"],
        paths["recent"],
        paths["state"],
    )
    if not all(path.exists() for path in required):
        return False

    state = load_json(paths["state"], default={}) or {}
    if not isinstance(state, dict):
        return False
    if state.get("needs_recompile") is True:
        return False

    recent_frontmatter, _ = parse_frontmatter(read_text(paths["recent"]))
    if recent_frontmatter.get("needs_recompile") is True:
        return False

    expected = {
        item["relative_path"]: (item.get("size"), item.get("mtime_ns"))
        for item in state.get("raw_sources", [])
        if isinstance(item, dict) and "relative_path" in item
    }
    current = {
        item["relative_path"]: (item.get("size"), item.get("mtime_ns"))
        for item in current_raw_fingerprints(project_root)
    }
    return expected == current


def _derive_title(document: ExtractedDocument) -> str:
    if document.text:
        for line in document.text.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                return stripped.lstrip("#").strip() or document.path.stem.replace("-", " ").title()
    return document.path.stem.replace("-", " ").replace("_", " ").title()


def _category_for(relative_path: str) -> str:
    parts = Path(relative_path).parts
    try:
        raw_index = parts.index("raw")
    except ValueError:
        return "misc"
    if raw_index + 1 < len(parts):
        return parts[raw_index + 1]
    return "misc"


def _page_body(document: ExtractedDocument, title: str, compiled_at: str) -> str:
    metadata = frontmatter_block(
        {
            "title": title,
            "source": document.relative_path,
            "status": document.status,
            "compiled_at": compiled_at,
        }
    )
    if document.status == "pending_extraction":
        body = (
            f"# {title}\n\n"
            f"Source: `{document.relative_path}`\n\n"
            "This raw document was preserved in the KB, but automatic extraction was not available.\n\n"
            f"Reason: {document.note or 'No extraction note was recorded.'}\n"
        )
    else:
        body = (
            f"# {title}\n\n"
            f"Source: `{document.relative_path}`\n\n"
            "## Summary\n\n"
            f"{excerpt(document.text, limit=320) or 'No summary was available.'}\n\n"
            "## Extracted Text\n\n"
            f"{document.text.strip()[:4000]}\n"
        )
    return metadata + "\n\n" + body


def _index_markdown(records: list[dict[str, Any]], compiled_at: str) -> str:
    lines = [
        "# Compiled Wiki Index",
        "",
        f"Last compiled: `{compiled_at}`",
        "",
    ]
    grouped: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        grouped.setdefault(record["category"], []).append(record)
    for category in sorted(grouped):
        lines.append(f"## {category.title()}")
        lines.append("")
        for record in grouped[category]:
            note = ""
            if record["status"] != "ok":
                note = f" ({record['status']})"
            lines.append(
                f"- [{record['title']}](pages/{record['page_name']}) - `{record['relative_path']}`{note}"
            )
        lines.append("")
    if not records:
        lines.append("No compiled knowledge pages are available yet.")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _recent_markdown(records: list[dict[str, Any]], compiled_at: str, status: str) -> str:
    pending = [record for record in records if record["status"] != "ok"]
    frontmatter = frontmatter_block(
        {
            "compiled_at": compiled_at,
            "needs_recompile": False,
            "status": status,
            "source_count": len(records),
            "pending_extraction_count": len(pending),
        }
    )
    lines = [
        "# Recent KB Activity",
        "",
        f"Compiled at `{compiled_at}`.",
        "",
    ]
    if not records:
        lines.append("No raw knowledge is available yet.")
        lines.append("")
    else:
        lines.append(f"- Compiled {len(records)} raw sources.")
        lines.append(f"- Pending extraction: {len(pending)}.")
        lines.append("")
        lines.append("## Most Recent Pages")
        lines.append("")
        for record in records[:10]:
            status_note = ""
            if record["status"] != "ok":
                status_note = f" [{record['status']}]"
            lines.append(f"- `{record['relative_path']}` -> `{record['page_name']}`{status_note}")
        lines.append("")
        if pending:
            lines.append("## Pending Extraction")
            lines.append("")
            for record in pending:
                lines.append(f"- `{record['relative_path']}`: {record.get('note') or 'No note recorded.'}")
            lines.append("")
    return frontmatter + "\n\n" + "\n".join(lines).rstrip() + "\n"


def compile_project(project_root: Path) -> dict[str, Any]:
    project_root = project_root.resolve()
    paths = ensure_kb_layout(project_root)
    raw_sources = collect_raw_source_files(project_root)
    compiled_at = utc_now_iso()

    if paths["pages_root"].exists():
        shutil.rmtree(paths["pages_root"])
    ensure_directory(paths["pages_root"])

    records: list[dict[str, Any]] = []
    for raw_source in raw_sources:
        document = extract_document(raw_source, project_root)
        page_name = page_name_for(document.relative_path)
        title = _derive_title(document)
        category = _category_for(document.relative_path)
        page_path = paths["pages_root"] / page_name
        write_text(page_path, _page_body(document, title, compiled_at))
        record = {
            **source_fingerprint(raw_source, project_root),
            "page_name": page_name,
            "page_relative_path": relative_key(page_path, project_root),
            "title": title,
            "category": category,
            "status": document.status,
            "summary": excerpt(document.text, limit=320),
            "note": document.note,
        }
        records.append(record)

    status = "current" if raw_sources else "empty"
    write_text(paths["index"], _index_markdown(records, compiled_at))
    write_text(paths["recent"], _recent_markdown(records, compiled_at, status))
    dump_json(
        paths["state"],
        {
            "kb_version": KB_VERSION,
            "compiled_at": compiled_at,
            "needs_recompile": False,
            "status": status,
            "raw_sources": current_raw_fingerprints(project_root),
            "pages": records,
            "pending_extraction_count": len([record for record in records if record["status"] != "ok"]),
        },
    )
    return {
        "compiled_at": compiled_at,
        "status": status,
        "source_count": len(raw_sources),
        "pending_extraction_count": len([record for record in records if record["status"] != "ok"]),
    }
