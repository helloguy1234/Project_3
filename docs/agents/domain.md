# Domain Docs

How engineering skills consume this repo's domain documentation when exploring the codebase.

## Before exploring, read these

- **`docs/GLOSSARY.md`**: canonical project terminology and avoided synonyms.
- **`docs/architecture-decisions/`**: accepted architecture decisions (`0001-*.md`, `0002-*.md`, ...) touching the area you are about to work in.

## File structure

Single-context repo with domain documentation under `docs/`:

```text
/
├── docs/
│   ├── GLOSSARY.md
│   └── architecture-decisions/
│       ├── 0001-scope-class-0-1-jump-tables.md
│       ├── 0002-exact-first-rodata-block-fallback.md
│       └── 0003-dual-staking-and-table-boundary-oracle.md
└── project/
```

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, spec, refactor proposal, hypothesis, or test name), use the term as defined in `docs/GLOSSARY.md`. Do not drift to synonyms listed under `_Avoid_`.

## Flag ADR conflicts

If your output contradicts an existing decision in `docs/architecture-decisions/`, surface it explicitly rather than silently overriding.
