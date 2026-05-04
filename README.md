# karpathy-kb-suite

Cross-tool skill suite for bootstrapping and maintaining a Karpathy-style project knowledge base across Codex and Claude.

## What This Ships

- `build-karpathy-kb`
  - bootstraps or adopts a project into a KB layout
  - discovers docs and existing agent instruction files
  - preserves existing docs and imports them into raw knowledge when needed
  - installs companion skill targets for Claude and Codex
  - ensures Claude has a global `SessionStart` hook for KB startup context

- `kb-compile`
  - compiles `doc/raw/**` into `doc/wiki/**`
  - rewrites `doc/wiki/_index.md`
  - rewrites `doc/wiki/_recent.md`
  - rewrites `doc/wiki/pages/*.md`
  - rewrites `doc/meta/kb-state.json`

## Design Goals

- Keep one shared source tree as the single source of truth.
- Render separate Claude and Codex installs from the shared source.
- Stay filesystem-only in v1.
- Preserve existing docs and instruction files instead of replacing them.
- Make bootstrap and compile flows idempotent.

## Repository Layout

```text
karpathy-kb-suite/
├── README.md
├── scripts/
│   ├── install_suite.py
│   └── render_suite.py
├── source/
│   ├── shared/
│   │   ├── python/karpathy_kb_suite/
│   │   └── templates/
│   ├── skills/
│   │   ├── build-karpathy-kb/
│   │   └── kb-compile/
│   └── suite-manifest.json
├── rendered/
│   ├── claude/
│   │   ├── commands/
│   │   └── skills/
│   └── codex/
│       └── skills/
└── tests/
    └── run_fixture_tests.py
```

## KB Layout Contract

Projects managed by this suite converge on:

```text
doc/
├── raw/
│   ├── daily/
│   ├── research/
│   ├── conversations/
│   └── imported/
├── wiki/
│   ├── _index.md
│   ├── _recent.md
│   └── pages/
└── meta/
    └── kb-state.json
```

## Behavior Summary

### `build-karpathy-kb`

- scans the current project for `txt`, `md`, `pdf`, `docx`, and `log`
- scans for `CLAUDE.md`, `.claude/CLAUDE.md`, `CODEX.md`, `AGENT.md`, and `AGENTS.md`
- treats a project as KB-ready only when the expected KB files exist and the workflow is referenced from agent instructions
- creates KB scaffolding without compiling when the project has no docs
- copies traditional docs into `doc/raw/imported/legacy/<relative-path>` without deleting originals
- compiles once when adopting loose or traditional docs
- leaves a current KB alone on rerun
- reconciles and recompiles stale or partial KBs

### `kb-compile`

- reads only from `doc/raw/**`
- ignores generated KB output as source input
- extracts text directly from `txt`, `md`, and `log`
- extracts `docx` text from the OOXML document body
- attempts `pdf` extraction if a parser is available
- preserves unreadable `pdf` or `docx` inputs in raw knowledge and marks them as pending extraction

## Wrappers And Agent Files

- Neutral shared instructions default to `AGENTS.md`.
- If the project already uses `AGENT.md`, that file remains the canonical neutral file.
- `CLAUDE.md` is created or updated as a thin wrapper around the neutral file.
- `CODEX.md` is created or updated as a Codex-facing reference file without assuming Codex auto-loads it.
- Managed additions are delimited with:
  - `<!-- karpathy-kb-suite:start -->`
  - `<!-- karpathy-kb-suite:end -->`

## Claude SessionStart Hook

The suite installs a global Claude `SessionStart` hook that points to the bundled `claude_sessionstart.py` wrapper inside the installed `kb-compile` skill. The hook:

- reads `doc/wiki/_recent.md` when present
- checks whether the KB is current
- emits concise startup context via `additionalContext`
- degrades safely when `_recent.md` is missing or stale

## Rendering Targets

Render the suite with:

```powershell
py .\scripts\render_suite.py
```

This generates:

- `rendered/claude/skills/build-karpathy-kb/`
- `rendered/claude/skills/kb-compile/`
- `rendered/claude/commands/kb-compile.md`
- `rendered/codex/skills/build-karpathy-kb/`
- `rendered/codex/skills/kb-compile/`

## Install Targets

Install into local Claude and Codex homes with:

```powershell
py .\scripts\install_suite.py
```

For testing or nonstandard homes:

```powershell
py .\scripts\install_suite.py --claude-home C:\tmp\fake-claude --codex-home C:\tmp\fake-codex
```

## Test And Validation

Run the fixture suite:

```powershell
py .\tests\run_fixture_tests.py
```

Validate rendered Codex skills with the Codex skill validator:

```powershell
py C:\Users\User\.codex\skills\.system\skill-creator\scripts\quick_validate.py .\rendered\codex\skills\build-karpathy-kb
py C:\Users\User\.codex\skills\.system\skill-creator\scripts\quick_validate.py .\rendered\codex\skills\kb-compile
```

## Current Scope

- Implemented: shared source, renderer, installer, bootstrap flow, compiler flow, wrapper merging, Claude hook integration, fixture tests
- Deferred: Mem0, pgvector, real Memory MCP providers, Codex session-start automation
