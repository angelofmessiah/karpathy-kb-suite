# Build Karpathy KB Workflow

## Project-Level Outcomes

- Empty project with no docs: create the KB skeleton and wrappers, but do not run `kb-compile`.
- Project with loose docs: preserve the originals, copy them into `doc/raw/imported/legacy/<relative-path>`, and compile once.
- Project with an existing Karpathy KB that is current: do not change compiled output.
- Project with a partial or stale KB: repair the layout and recompile.

## Compatibility Rules

- Prefer `AGENT.md` when the project already uses it.
- Otherwise prefer `AGENTS.md` as the neutral wrapper file.
- Prefer an existing `CLAUDE.md`; fall back to `.claude/CLAUDE.md`; otherwise create `CLAUDE.md`.
- Always create or update `CODEX.md`, but do not assume Codex auto-loads it.

## Import Rules

- Preserve every imported file at its original location.
- Skip files already under `doc/raw/`, `doc/wiki/`, and `doc/meta/`.
- Exclude agent instruction files from raw knowledge imports.
- Preserve the project-relative path under `doc/raw/imported/legacy/`.
