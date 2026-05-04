---
name: kb-compile
description: Compile the Karpathy-style raw knowledge tree under doc/raw into doc/wiki and doc/meta. Use when raw knowledge changed, _recent.md says a recompile is needed, or the compiled wiki is missing or stale.
disable-model-invocation: true
shell: powershell
---

# KB Compile

Compile the Karpathy-style raw knowledge tree into a generated wiki and staleness manifest.

## Workflow

1. Treat the current working directory as the project root unless the user explicitly points elsewhere.
2. Locate the bundled `scripts/kb_compile.py` entrypoint from this installed skill or from the shared suite root.
3. Run the script with `py` from the project root.
4. Summarize what was compiled, which raw sources were pending extraction, and whether the KB is current afterward.

## Required Output

- Rewrite `doc/wiki/_index.md`.
- Rewrite `doc/wiki/_recent.md` with machine-readable frontmatter containing at least `compiled_at`, `needs_recompile`, and `status`.
- Rewrite `doc/wiki/pages/*.md`.
- Rewrite `doc/meta/kb-state.json`.

## Behavior Notes

- Read from `doc/raw/**`.
- Ignore `doc/wiki/**` and `doc/meta/**` as source inputs.
- Extract plain text from `txt`, `md`, and `log` directly.
- Extract `docx` text when the format is readable.
- Attempt `pdf` extraction if a parser is available; otherwise keep the file in raw knowledge and mark it as pending extraction.

## References

- See [references/compiled-layout.md](references/compiled-layout.md) for the generated file contract.
