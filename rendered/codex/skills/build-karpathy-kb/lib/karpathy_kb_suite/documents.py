"""Document discovery and extraction for the Karpathy KB suite."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree
import zipfile

from .constants import AGENT_FILE_CANDIDATES, DOC_EXTENSIONS, IGNORED_DIRECTORY_NAMES
from .helpers import compact_whitespace, read_text, relative_key


@dataclass(slots=True)
class ExtractedDocument:
    path: Path
    relative_path: str
    status: str
    text: str
    note: str | None = None


def find_agent_files(project_root: Path) -> list[Path]:
    results: list[Path] = []
    for candidate in AGENT_FILE_CANDIDATES:
        path = project_root / candidate
        if path.exists() and path.is_file():
            results.append(path)
    return sorted(results)


def _walk_document_files(project_root: Path) -> list[Path]:
    files: list[Path] = []
    for path in project_root.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in DOC_EXTENSIONS:
            continue
        if any(part in IGNORED_DIRECTORY_NAMES for part in path.relative_to(project_root).parts):
            continue
        files.append(path)
    return sorted(files)


def discover_project_inputs(project_root: Path) -> tuple[list[Path], list[Path]]:
    with ThreadPoolExecutor(max_workers=2) as executor:
        document_future = executor.submit(_walk_document_files, project_root)
        agent_future = executor.submit(find_agent_files, project_root)
        return document_future.result(), agent_future.result()


def _extract_docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        document_xml = archive.read("word/document.xml")
    root = ElementTree.fromstring(document_xml)
    text_nodes = []
    for element in root.iter():
        if element.tag.endswith("}t") and element.text:
            text_nodes.append(element.text)
    return "\n".join(text_nodes)


def _extract_pdf_text(path: Path) -> str | None:
    parsers: list[tuple[str, callable]] = []
    try:
        from pypdf import PdfReader  # type: ignore

        parsers.append(
            (
                "pypdf",
                lambda file_path: "\n".join(
                    page.extract_text() or "" for page in PdfReader(str(file_path)).pages
                ),
            )
        )
    except Exception:
        pass

    try:
        from PyPDF2 import PdfReader as LegacyPdfReader  # type: ignore

        parsers.append(
            (
                "PyPDF2",
                lambda file_path: "\n".join(
                    page.extract_text() or "" for page in LegacyPdfReader(str(file_path)).pages
                ),
            )
        )
    except Exception:
        pass

    for _name, parser in parsers:
        try:
            extracted = parser(path)
        except Exception:
            continue
        if compact_whitespace(extracted):
            return extracted

    return None


def extract_document(path: Path, project_root: Path) -> ExtractedDocument:
    relative_path = relative_key(path, project_root)
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md", ".log"}:
        return ExtractedDocument(path, relative_path, "ok", read_text(path))
    if suffix == ".docx":
        try:
            return ExtractedDocument(path, relative_path, "ok", _extract_docx_text(path))
        except (KeyError, zipfile.BadZipFile, ElementTree.ParseError) as exc:
            return ExtractedDocument(
                path,
                relative_path,
                "pending_extraction",
                "",
                f"DOCX extraction failed: {exc}",
            )
    if suffix == ".pdf":
        extracted = _extract_pdf_text(path)
        if extracted is None:
            return ExtractedDocument(
                path,
                relative_path,
                "pending_extraction",
                "",
                "No PDF parser was available for this environment.",
            )
        return ExtractedDocument(path, relative_path, "ok", extracted)

    return ExtractedDocument(path, relative_path, "pending_extraction", "", "Unsupported type.")


def referenced_kb_workflow(paths: Iterable[Path]) -> bool:
    for path in paths:
        text = read_text(path)
        if "karpathy-kb-suite" in text or "/kb-compile" in text or "doc/wiki/_recent.md" in text:
            return True
    return False
