"""Constants used by the Karpathy KB skill suite."""

from pathlib import Path

DOC_EXTENSIONS = {".txt", ".md", ".pdf", ".docx", ".log"}
RAW_SUBDIRECTORIES = ("daily", "research", "conversations", "imported")
KB_VERSION = "1"
MANAGED_START = "<!-- karpathy-kb-suite:start -->"
MANAGED_END = "<!-- karpathy-kb-suite:end -->"
MANAGED_HEADER = "## Karpathy KB Workflow"
SUITE_ENV_ROOT = "KARPATHY_KB_SUITE_ROOT"
CLAUDE_HOME_ENV = "KARPATHY_KB_CLAUDE_HOME"
CODEX_HOME_ENV = "KARPATHY_KB_CODEX_HOME"
AGENT_FILE_CANDIDATES = (
    "CLAUDE.md",
    ".claude/CLAUDE.md",
    "CODEX.md",
    "AGENT.md",
    "AGENTS.md",
)
IGNORED_DIRECTORY_NAMES = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    ".mypy_cache",
    ".pytest_cache",
    "__pycache__",
    "node_modules",
    "venv",
}
IMPORT_EXCLUDED_PREFIXES = (
    Path("doc") / "raw",
    Path("doc") / "wiki",
    Path("doc") / "meta",
)
