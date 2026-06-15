# Operations (runbook)

Practical guide to run and diagnose the pipeline locally.

## Normal flow

```powershell
copy .env.example .env          # first time
# edit OECD_API_URL in .env
pip install -e ".[dev]"
.\Makefile.ps1 pipeline         # extract + load
```

Expected output: INFO logs with `elapsed_seconds`; SQLite at `data/oecd_finance.db`; new CSV in `data/raw/`.

## Isolated commands

| Command | Effect |
|---------|--------|
| `oecd-pipeline --extract` | Download only → `data/raw/` |
| `oecd-pipeline --load` | Transform + SQLite (uses latest raw CSV) |
| `oecd-pipeline --load --dry-run` | Transform without writing DB |
| `.\Makefile.ps1 test` | pytest |

## Exit codes

| Code | Meaning |
|------|---------|
| `0` | Success |
| `1` | `ExtractError`, `TransformError`, or `StoreError` — check stderr |

## Common failures

### `OECD API URL is empty`

`.env` missing `OECD_API_URL` or file not found. See [configuration.md](configuration.md).

### `OECD API returned HTTP 503` (after retries)

API unavailable or rate limited. Temporarily increase `OECD_EXTRACT_MAX_ATTEMPTS` / backoff; if it persists, the issue is on OECD's side.

### `No raw CSV files found`

Ran `--load` without `--extract` first and `data/raw/` is empty.

### `Unexpected CSV format (missing STRUCTURE column)`

CSV is not the expected SDMX format or download was truncated. Check URL and raw file; after transform failure, file goes to quarantine.

### `Missing expected columns: [...]`

OECD dataset with different dimensions than used in development. Adjust query in Data Explorer or extend `column_map` in `transform.py`.

## Dead-letter queue (quarantine)

When `run_transform` fails after reading a raw CSV:

1. File moved from `data/raw/` → `data/quarantine/{name}_{timestamp}.csv`
2. `{name}_{timestamp}.reason.txt` created with error message

**Manual recovery:**

1. Read `.reason.txt`
2. Fix root cause (URL, columns, corrupted file)
3. Put valid CSV back in `data/raw/` or re-run `extract`
4. `oecd-pipeline --load`

There is no automatic quarantine reprocessing — by design.

## Inspect SQLite

```powershell
sqlite3 data/oecd_finance.db "SELECT COUNT(*) FROM gov_expenditure_facts;"
sqlite3 data/oecd_finance.db "SELECT * FROM gov_expenditure_facts LIMIT 5;"
```

## Local cleanup

Safe to delete (regenerable):

- `data/raw/*.csv`
- `data/quarantine/*`
- `data/oecd_finance.db`

Keep `.gitkeep` in versioned empty directories.

## Observability

Logs go to stderr, format defined in `log_config.py`. Useful fields:

- `elapsed_seconds` — per-stage performance
- `fetch attempt N/M failed` — retry in progress
- `quarantined raw csv path=...` — DLQ triggered

No Prometheus metrics, tracing, or alerts — out of scope for v0.1.
