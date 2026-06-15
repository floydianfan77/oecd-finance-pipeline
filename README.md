# OECD Finance Pipeline

Batch ETL for public [OECD](https://data-explorer.oecd.org/) data (government finance / COFOG) → SQLite. Portfolio project: extract with retry, transform with DLQ, idempotent load, 11 unit tests.

**Repository:** https://github.com/floydianfan77/oecd-finance-pipeline

## Quick start

```powershell
cd "OECD Finance Project"
copy .env.example .env
# Set OECD_API_URL — see docs/configuration.md
pip install -e ".[dev]"
.\Makefile.ps1 pipeline
.\Makefile.ps1 test
```

## Pipeline

```mermaid
flowchart LR
  API[OECD API] -->|HTTP + retry| RAW[data/raw/]
  RAW --> TRANS[transform]
  TRANS -->|OK| DB[(gov_expenditure_facts)]
  TRANS -->|error| DLQ[data/quarantine/]
```

| Stage | Command | Output |
|-------|---------|--------|
| Extract | `oecd-pipeline --extract` | Timestamped CSV in `data/raw/` |
| Load | `oecd-pipeline --load` | SQLite at `data/oecd_finance.db` |
| Dry-run | `oecd-pipeline --load --dry-run` | Transform only, no DB write |

## Documentation

Full index: **[docs/README.md](docs/README.md)**

| Doc | Topic |
|-----|-------|
| [architecture.md](docs/architecture.md) | Modules, schema, design decisions |
| [configuration.md](docs/configuration.md) | `.env` variables |
| [testing.md](docs/testing.md) | Test strategy, mocks |
| [operations.md](docs/operations.md) | Runbook and troubleshooting |
| [study-notes.md](docs/study-notes.md) | Python syntax used in this project |
| [known-limitations.md](docs/known-limitations.md) | Technical debt (read before extending) |
| [devlog.md](docs/devlog.md) | Implementation history |

## Structure

```
src/oecd_finance/     # extract, transform, store, load, quarantine, cli
tests/                # test_pipeline.py + fixtures
docs/                 # technical documentation (English)
data/                 # raw, quarantine, db (local, gitignored)
```

## Roadmap

- [ ] Read-only FastAPI (`/health`, queries)
- [ ] CI (GitHub Actions)
- [ ] UNIQUE constraint on `gov_expenditure_facts`

## License

MIT — [LICENSE](LICENSE)
