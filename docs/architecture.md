# Architecture

## Overview

Three-stage batch ETL pipeline, driven by CLI. No scheduler, message queue, or HTTP API in this version.

```mermaid
flowchart TB
  subgraph extract
    A[OECD SDMX API] --> B[fetch_csv + retry]
    B --> C[save_raw_csv]
    C --> D[data/raw/oecd_gov_cofog_*.csv]
  end
  subgraph load
    D --> E[latest_raw_csv]
    E --> F[read_raw_csv + normalize_facts]
    F -->|TransformError| G[data/quarantine/]
    F -->|OK| H[load_facts]
    H --> I[(gov_expenditure_facts)]
  end
  CLI[oecd-pipeline] --> extract
  CLI --> load
```

## Modules and responsibilities

| Module | Responsibility | Does not |
|--------|----------------|----------|
| `config.py` | Load `Settings` from env + `.env` | Validate OECD URL |
| `extract.py` | HTTP download, retry, raw persistence | Parse CSV |
| `transform.py` | Parse, DATAFLOW filter, normalization | Write SQLite |
| `store.py` | DDL + SQLite load | Transform CSV |
| `load.py` | Orchestrate transform → store | Download |
| `quarantine.py` | DLQ: move file + reason | Auto-reprocess |
| `cli.py` | Arguments, logging, exit codes | Business logic |
| `log_config.py` | Global log format | Per-module log setup |

**Rule:** dependencies flow in one direction — `cli` → `extract`/`load` → `transform`/`store` → `quarantine`. `config` is cross-cutting.

## Data schema

### Raw (OECD SDMX CSV)

- Format: CSV with SDMX columns + human labels (`Reference area`, `TIME_PERIOD`, `OBS_VALUE`, …).
- Only rows with `STRUCTURE == "DATAFLOW"` enter the analytical model.
- Filename pattern: `oecd_gov_cofog_{UTC_timestamp}.csv`.

### Normalized (DataFrame / SQLite)

Table `gov_expenditure_facts`:

| Column | SQLite type | OECD source |
|--------|-------------|-------------|
| `country` | TEXT | `Reference area` |
| `expenditure_function` | TEXT | `Expenditure` |
| `unit` | TEXT | `Unit of measure` |
| `year` | INTEGER | `TIME_PERIOD` |
| `value` | REAL | `OBS_VALUE` |

**Note:** fixed mapping in `normalize_facts`. If OECD changes labels or column codes, the pipeline fails explicitly (`TransformError`) — intentional fail-loud behavior, not fail-silent.

## Design decisions

### Idempotent load via DELETE + INSERT

`load_facts` deletes all rows and re-inserts the current batch. Simple and correct for a small dataset with full replacement.

**Trade-off:** not suitable for incremental multi-source history without evolving the model (see [known-limitations.md](known-limitations.md)).

### DLQ on transform, not extract

Failed HTTP → retry + `ExtractError` (nothing sent to quarantine). Downloaded but invalid CSV → quarantine + `TransformError`.

Correct separation: network vs. data quality.

### Retry only on extract

Transform and load are local and fast; retry with backoff on the network avoids transient failures without masking parse bugs.

### `settings` as singleton

`settings = Settings()` on import. Acceptable for batch CLI; **unsuitable** if you later run parallel tests mutating env or serve multiple tenants — inject `Settings` explicitly (already done in `run_extract(settings)` etc., but the CLI uses the global).

## Extension points (roadmap)

1. **FastAPI** — read-only layer over SQLite; do not re-run ETL per request.
2. **`data/processed/`** — optional parquet after transform (analytical cache).
3. **CI** — pytest on push; no integration test against the live API (flaky, slow).

## External references

- [OECD Data Explorer](https://data-explorer.oecd.org/)
- Dataset used in development: Government Finances / COFOG (e.g. USA, 2020–2024)
