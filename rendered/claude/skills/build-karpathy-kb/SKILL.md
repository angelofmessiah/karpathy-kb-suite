---
name: build-karpathy-kb
description: Bootstrap or adopt a project into a Karpathy-style knowledge base. Use when a repository needs doc discovery, KB scaffolding, companion skill installation, wrapper instruction updates, or a one-time migration from traditional docs into doc/raw and doc/wiki.
disable-model-invocation: true
shell: powershell
---

# Build Karpathy KB

Bootstrap or adopt the current project into the Karpathy-style knowledge base layout without deleting existing documentation.

## Workflow

1. Treat the current working directory as the project root unless the user explicitly points you elsewhere.
2. Locate the bundled `scripts/build_karpathy_kb.py` entrypoint from this installed skill or from the shared suite root.
3. Run the script with `py`, let it inspect the project, install missing companion targets, reconcile wrappers, and compile only when needed.
4. After the script finishes, summarize what it changed and whether the project was already compliant.

## How To Locate The Entrypoint

- Prefer `scripts/build_karpathy_kb.py` bundled with this skill.
- If the installed skill directory is not obvious, search these standard locations:
  - `~/.codex/skills/build-karpathy-kb/`
  - `~/.claude/skills/build-karpathy-kb/`
  - `<shared-suite-root>/rendered/codex/skills/build-karpathy-kb/`
  - `<shared-suite-root>/rendered/claude/skills/build-karpathy-kb/`
  - `<shared-suite-root>/source/skills/build-karpathy-kb/`
- Run the entrypoint from the project root so imported document paths are preserved correctly.

## Expected Behavior

- Scan project docs in `txt`, `md`, `pdf`, `docx`, and `log` formats.
- Read and preserve existing `CLAUDE.md`, `.claude/CLAUDE.md`, `CODEX.md`, `AGENT.md`, and `AGENTS.md`.
- Standardize the KB layout under `doc/raw/`, `doc/wiki/`, and `doc/meta/`.
- Copy traditional docs into `doc/raw/imported/legacy/<relative-path>` without deleting originals.
- Install or sync the companion `kb-compile` targets for Claude and Codex when the shared suite root is available.
- Ensure Claude has a `SessionStart` hook that injects the `_recent.md` digest as startup context.

## References

- See [references/workflow.md](references/workflow.md) for the concrete adoption rules and idempotency expectations.
