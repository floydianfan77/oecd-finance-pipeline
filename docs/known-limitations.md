# Known limitations and technical debt

Honest list of what this project **does not** do well yet. Documenting this avoids repeated mistakes and signals professional maturity.

## Product limitations

| Limitation | Impact | Future mitigation |
|------------|--------|-------------------|
| Full replace load (`DELETE` + `INSERT`) | Loses history between runs if dataset scope changes | UPSERT with natural key or snapshot table |
| No primary key / unique constraint | Duplicates impossible today only because we wipe the table first | `(country, expenditure_function, unit, year)` UNIQUE |
| `latest_raw_csv` by filename sort | Works with ISO timestamp in filename; breaks if naming changes | Sort by `st_mtime` |
| `processed_dir` unused | Dead config | Post-transform parquet or remove from config |
| No HTTP API | CLI + local SQLite only | Read-only FastAPI |
| No CI | Regressions only if pytest run locally | GitHub Actions |
| No API integration test | OECD contract regressions go unnoticed | Optional `@pytest.mark.integration` test |

## Code limitations

| Item | Severity | Notes |
|------|----------|-------|
| Global `settings` in `config.py` | Low | Fine for CLI; env-dependent tests need care |
| `QuarantineError` untested | Low | Rare path (disk full, permissions, etc.) |
| Import order in `load.py` not PEP 8 | Cosmetic | `perf_counter` after local imports |
| Inconsistent formatting in `test_pipeline.py` | Cosmetic | Stray comma in column list — add formatter when CI exists |
| Mixed PT/EN comments in source | Low | Standardize on English in code (docs are English) |

## What is **not** worth doing now

Conscious decisions — saying **no** is also professional practice:

1. **Document every Python builtin** — use official docs + lean `study-notes.md`.
2. **Test live API in CI** — unstable; mocks are enough for internal logic.
3. **Microservices / Kafka** — over-engineering for local batch.
4. **500-line README** — README sells the project; detail lives in `docs/`.
5. **100% coverage as a goal** — useful goal is critical paths and domain failures.

## Checklist before v0.2

- [ ] GitHub Actions + pytest
- [ ] FastAPI `/health` + one query
- [ ] PK or UNIQUE on `gov_expenditure_facts`
- [ ] `ruff` or `black` in pre-commit
- [ ] Remove or implement `processed_dir`
