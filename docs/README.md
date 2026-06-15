# Documentation

Index for the **OECD Finance Pipeline**. Read in this order when returning to the project after a break.

| Document | Audience | Content |
|----------|----------|---------|
| [../README.md](../README.md) | Visitor / recruiter | Overview, quick setup, commands |
| [architecture.md](architecture.md) | Developer | Modules, data flow, SQLite schema, decisions |
| [configuration.md](configuration.md) | Operator | Environment variables (single source of truth) |
| [testing.md](testing.md) | Developer | Test strategy, mocks, how to run |
| [operations.md](operations.md) | Operator | Runbook, common failures, DLQ |
| [study-notes.md](study-notes.md) | Learning | Python syntax used in the codebase |
| [devlog.md](devlog.md) | History | Chronology of what was built |
| [known-limitations.md](known-limitations.md) | Everyone | Technical debt and what **not** to do yet |

## Documentation policy

Rules for this repository:

1. **Short README** — no long tables or mock/`with` tutorials; points to `docs/`.
2. **One source per topic** — configuration lives in `configuration.md`; testing in `testing.md`.
3. **Honesty** — limitations documented in `known-limitations.md`, not hidden.
4. **No generic Python tutorial** — `study-notes.md` covers only what this project uses; use official docs to learn the language.
5. **Update docs in the same PR/commit as code changes** — prevents drift.
6. **English only** — all documentation under `docs/` and the root README are written in English.

## What we deliberately do not document

- OECD API content beyond what is needed to build the URL — it changes outside our control; a link to the Data Explorer is enough.
- Every line of pandas/SQL — the code is the reference; docs explain **decisions**, not reimplementations.
