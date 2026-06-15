# Configuration

Single source of truth for environment variables. Copy `.env.example` to `.env` and fill in values.

Required prefix: **`OECD_`** (defined in `config.py` via `pydantic-settings`).

## Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `OECD_API_URL` | string | `""` | OECD SDMX URL. **Required** for `--extract`. |
| `OECD_DATABASE_PATH` | path | `{PROJECT_ROOT}/data/oecd_finance.db` | Output SQLite file |
| `OECD_RAW_DIR` | path | `{PROJECT_ROOT}/data/raw` | Downloaded CSV files |
| `OECD_PROCESSED_DIR` | path | `{PROJECT_ROOT}/data/processed` | Reserved (not used yet) |
| `OECD_QUARANTINE_DIR` | path | `{PROJECT_ROOT}/data/quarantine` | DLQ for invalid CSV files |
| `OECD_REQUEST_TIMEOUT_SECONDS` | int ≥ 10 | `120` | HTTP timeout per attempt |
| `OECD_EXTRACT_MAX_ATTEMPTS` | int ≥ 1 | `4` | Download attempts |
| `OECD_EXTRACT_RETRY_BACKOFF_SECONDS` | float ≥ 0 | `2.0` | Pause between attempts (seconds) |

`PROJECT_ROOT` = repository root directory (computed in `config.py`, not an env variable).

## Validation

- Numeric fields have minimum bounds (`ge=`) — invalid values fail when `Settings` is initialized.
- `extra="ignore"` — unknown variables in `.env` are ignored (typos in names still fail silently if the prefix is wrong).

## Example `.env`

```env
OECD_API_URL=https://sdmx.oecd.org/...&startPeriod=2020&endPeriod=2024
OECD_DATABASE_PATH=data/oecd_finance.db
OECD_EXTRACT_MAX_ATTEMPTS=4
OECD_EXTRACT_RETRY_BACKOFF_SECONDS=2
```

## How to obtain `OECD_API_URL`

1. Open [OECD Data Explorer](https://data-explorer.oecd.org/).
2. Select dimensions (country, period, etc.).
3. **Developer API** → copy URL.
4. The pipeline adds `format=csvfilewithlabels` if missing (`ensure_csv_format`).

Do not commit `.env` — it contains your dataset filters; `.env.example` stays with empty values.

## Makefile.ps1

The Makefile loads `.env` manually before calling `oecd-pipeline`. Running `oecd-pipeline` directly in the shell **without** exporting variables relies on `env_file` in `Settings` (reads `.env` from `PROJECT_ROOT`).
