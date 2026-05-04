# Compiled Layout Contract

## Required Files

- `doc/wiki/_index.md`
- `doc/wiki/_recent.md`
- `doc/wiki/pages/*.md`
- `doc/meta/kb-state.json`

## `_recent.md` Frontmatter

The generated frontmatter must include:

- `compiled_at`
- `needs_recompile`
- `status`

It may also include counts and other machine-readable metadata that help bootstrap and hook scripts decide whether the wiki is fresh.

## `kb-state.json`

The state file is the authoritative staleness manifest. It stores:

- KB format version
- last compile timestamp
- needs-recompile status
- raw source fingerprints
- extraction status per source

## Page Generation

- Keep pages deterministic.
- Use stable filenames derived from the raw source path.
- Include the original source path in page frontmatter.
- Mark pending extraction clearly when raw content could not be parsed.
