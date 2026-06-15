# Devlog — OECD Finance Pipeline

Step-by-step build log (learning mode). FastAPI deferred to a later phase.

## Phase 1 — Skeleton and configuration

- Python layout with `src/oecd_finance/`, `pyproject.toml`, entry point `oecd-pipeline`.
- `config.py` with `pydantic-settings` and `OECD_` prefix (URL, paths, timeout).
- `Makefile.ps1` for `install`, `extract`, `load`, `pipeline`, `test`.
- `.env.example` documenting variables; local `.env` gitignored.

## Phase 2 — Extract

- `ensure_csv_format` — ensures `format=csvfilewithlabels` on SDMX URL.
- `fetch_csv` — GET with `requests`, configurable timeout.
- `save_raw_csv` — writes bytes (avoids `\r\r\n` from `write_text` on Windows).
- `run_extract` — orchestrates download + save with logs and `elapsed_seconds`.

## Phase 3 — Transform and load

- `latest_raw_csv` — picks latest CSV in `data/raw/`.
- `read_raw_csv` — reads CSV; filters rows where first column is `DATAFLOW`.
- `normalize_facts` — renames label columns to fixed schema (`TIME_PERIOD`, `OBS_VALUE`, etc.).
- `store.py` — `init_db`, table `gov_expenditure_facts`, `load_facts` (DELETE + `to_sql`).
- `run_load` — transform → store; `--dry-run` skips DB write.

## Phase 4 — Observability

- `log_config.py` — `[LEVEL] module: message` format.
- CLI without `print`; errors via `logger.error` + `SystemExit(1)`.
- Each `run_*` logs start, end, and duration.

## Phase 5 — DLQ (quarantine)

- `quarantine.py` — `move_to_quarantine` with `shutil.move` + `.reason.txt`.
- `run_transform` sends invalid CSV to `data/quarantine/` and raises `TransformError`.
- Config `OECD_QUARANTINE_DIR`; directory gitignored except `.gitkeep`.

## Phase 6 — Extract retry

- `OECD_EXTRACT_MAX_ATTEMPTS` (default 4) and `OECD_EXTRACT_RETRY_BACKOFF_SECONDS` (default 2).
- Loop in `fetch_csv` with `logger.warning` between attempts.
- Mock tests: success on 3rd attempt; failure after max exhausted.

## Phase 7 — Tests

Fixture `tests/fixtures/sample_oecd.csv` (header + 3 `DATAFLOW` rows).

| Test | Coverage |
|------|----------|
| `ensure_csv_format` | URL with/without format parameter |
| `fetch_csv` | HTTP success / HTTP error |
| `fetch_csv` retry | Late success / exhaustion |
| `read_raw_csv` | local fixture |
| `normalize_facts` | clean columns |
| `load_facts` | SQLite in tmp_path |
| `move_to_quarantine` | move + reason file |
| `run_transform` quarantine | invalid CSV → DLQ |

**Status:** 11 passed (`pytest tests -v`).

## Next steps (paused)

- Read-only FastAPI: `queries.py`, `/health`, query endpoints over `gov_expenditure_facts`.
- GitHub Actions CI.
- See checklist in [known-limitations.md](known-limitations.md).

## Phase 8 — Documentation

- `docs/README.md` — index and documentation policy (no README duplication).
- `architecture.md`, `configuration.md`, `testing.md`, `operations.md`, `known-limitations.md`.
- `study-notes.md` — Python syntax used in the codebase (not a generic tutorial).
- Lean README pointing to `docs/`.
- Fix: typo `exmpty` → `empty` in `extract.py`.
- All documentation standardized to **English**.

## Useful commands

```powershell
.\Makefile.ps1 pipeline
.\Makefile.ps1 test
oecd-pipeline --help
```
