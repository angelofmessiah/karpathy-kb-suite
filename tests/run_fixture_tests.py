#!/usr/bin/env python3
"""Fixture-style verification for the Karpathy KB suite."""

from __future__ import annotations

import json
import shutil
import unittest
import zipfile
from pathlib import Path
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source" / "shared" / "python"))

from karpathy_kb_suite.bootstrap import run_build
from karpathy_kb_suite.compiler import compile_project, is_kb_current
from karpathy_kb_suite.helpers import load_json, read_text
from karpathy_kb_suite.render import render_suite


def _make_docx(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""
    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""
    document = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p><w:r><w:t>{text}</w:t></w:r></w:p>
  </w:body>
</w:document>"""
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("word/document.xml", document)


class SuiteTests(unittest.TestCase):
    def setUp(self) -> None:
        render_suite(ROOT)
        temp_root = ROOT / "tests" / "_tmp"
        temp_root.mkdir(parents=True, exist_ok=True)
        self.temp_dir = temp_root / f"karpathy-kb-suite-{uuid4().hex}"
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.addCleanup(lambda: shutil.rmtree(self.temp_dir, ignore_errors=True))
        self.claude_home = self.temp_dir / "fake-home" / ".claude"
        self.codex_home = self.temp_dir / "fake-home" / ".codex"

    def _run_build(self, project_root: Path) -> dict:
        return run_build(
            project_root,
            suite_root=ROOT,
            claude_home=self.claude_home,
            codex_home=self.codex_home,
        )

    def test_empty_project_creates_skeleton_without_compile(self) -> None:
        project = self.temp_dir / "empty"
        project.mkdir()
        report = self._run_build(project)
        self.assertIsNone(report["compiled"])
        self.assertTrue((project / "doc" / "raw").exists())
        self.assertTrue((project / "doc" / "wiki" / "_recent.md").exists())
        self.assertTrue((project / "AGENTS.md").exists())
        settings = load_json(self.claude_home / "settings.json", default={})
        self.assertIn("hooks", settings)
        self.assertTrue((self.codex_home / "skills" / "kb-compile" / "SKILL.md").exists())

    def test_loose_docs_are_imported_and_compiled(self) -> None:
        project = self.temp_dir / "loose-docs"
        project.mkdir()
        (project / "README.md").write_text("# Overview\n\nImportant notes.\n", encoding="utf-8")
        (project / "notes.txt").write_text("meeting notes\n", encoding="utf-8")
        _make_docx(project / "research.docx", "docx findings")
        report = self._run_build(project)
        self.assertIsNotNone(report["compiled"])
        self.assertTrue((project / "doc" / "raw" / "imported" / "legacy" / "README.md").exists())
        self.assertTrue((project / "doc" / "wiki" / "_index.md").exists())
        self.assertIn("research.docx", read_text(project / "doc" / "wiki" / "_index.md"))

    def test_traditional_doc_directory_is_adopted(self) -> None:
        project = self.temp_dir / "traditional-doc"
        (project / "doc").mkdir(parents=True)
        (project / "doc" / "guide.md").write_text("# Guide\n\nTraditional docs.\n", encoding="utf-8")
        report = self._run_build(project)
        self.assertIsNotNone(report["compiled"])
        adopted = project / "doc" / "raw" / "imported" / "legacy" / "doc" / "guide.md"
        self.assertTrue(adopted.exists())
        self.assertTrue((project / "doc" / "wiki" / "pages").exists())

    def test_current_kb_is_idempotent(self) -> None:
        project = self.temp_dir / "ready-kb"
        project.mkdir()
        (project / "doc" / "raw" / "daily").mkdir(parents=True)
        (project / "doc" / "raw" / "daily" / "2026-05-04.md").write_text(
            "# Daily\n\nAlready in KB.\n",
            encoding="utf-8",
        )
        self._run_build(project)
        first_recent = read_text(project / "doc" / "wiki" / "_recent.md")
        report = self._run_build(project)
        second_recent = read_text(project / "doc" / "wiki" / "_recent.md")
        self.assertIn("already current", " ".join(report["notes"]).lower())
        self.assertEqual(first_recent, second_recent)

    def test_stale_kb_recompiles(self) -> None:
        project = self.temp_dir / "stale-kb"
        project.mkdir()
        (project / "doc" / "raw" / "research").mkdir(parents=True)
        raw_file = project / "doc" / "raw" / "research" / "topic.md"
        raw_file.write_text("# Topic\n\nInitial\n", encoding="utf-8")
        self._run_build(project)
        raw_file.write_text("# Topic\n\nUpdated\n", encoding="utf-8")
        report = self._run_build(project)
        self.assertIsNotNone(report["compiled"])
        self.assertTrue(is_kb_current(project))
        recent = read_text(project / "doc" / "wiki" / "_recent.md")
        self.assertIn("Compiled at", recent)

    def test_existing_agent_files_are_merged(self) -> None:
        project = self.temp_dir / "agent-merge"
        project.mkdir()
        (project / "AGENT.md").write_text("# Existing Agent Notes\n\nKeep this.\n", encoding="utf-8")
        (project / "CLAUDE.md").write_text("# Existing Claude Notes\n\nKeep this too.\n", encoding="utf-8")
        self._run_build(project)
        self.assertIn("Keep this.", read_text(project / "AGENT.md"))
        self.assertIn("karpathy-kb-suite:start", read_text(project / "AGENT.md"))
        self.assertIn("Keep this too.", read_text(project / "CLAUDE.md"))
        self.assertIn("karpathy-kb-suite:start", read_text(project / "CODEX.md"))


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SuiteTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
