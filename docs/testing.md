# Testing

## Commands

```powershell
pytest tests -v                           # full suite
pytest tests/test_pipeline.py -v          # pipeline only
pytest tests/test_pipeline.py::test_fetch_csv_retries_then_succeeds -v   # single test
.\Makefile.ps1 test
```

Current state: **11 tests**, all unit tests, no network.

## Strategy

| Layer | What we test | How |
|-------|--------------|-----|
| Pure functions | `ensure_csv_format`, `normalize_facts` | Direct input/output |
| Local I/O | `read_raw_csv`, `load_facts`, quarantine | CSV fixture or `tmp_path` |
| HTTP | `fetch_csv`, retry | `unittest.mock.patch` on `requests.get` |
| Orchestration | `run_transform` + DLQ | Invalid CSV in `tmp_path` |

### What we do **not** test (and why)

- **Live OECD API call** — slow, flaky, depends on network and external data. Manual integration via `.\Makefile.ps1 extract`.
- **`run_extract` / `run_load` end-to-end** — little extra value over covered functions; add when wiring grows or CI uses larger fixtures.
- **`QuarantineError`** — `shutil.move` failure path hard to simulate without heavy mocking; low risk.

Acceptable for portfolio v0.1. **Not** acceptable to claim “100% covered” — see [known-limitations.md](known-limitations.md).

## Conventions

- File: `tests/test_pipeline.py` — group by domain; split when it grows (`test_extract.py`, `test_transform.py`).
- Static fixtures: `tests/fixtures/`.
- Always use `tmp_path` for SQLite and filesystem — never write to `data/` during tests.
- Mock: patch in the **consumer module** (`oecd_finance.extract.requests.get`), not global `requests`.

## Mock and `with`

Syntax details: [study-notes.md](study-notes.md#2-mock-and-patch--testing-without-network).

Professional summary:

- `return_value` — stable scenario (single success or failure).
- `side_effect=[...]` — sequence (retry).
- Patch `sleep` — retry tests must not sleep for real.
- `as mock_get` — `call_count` and argument asserts prove behavior, not just output.

## Fixture `sample_oecd.csv`

Minimal CSV with simplified real SDMX header and 3 `DATAFLOW` rows. Used by read and normalize tests.

If OECD changes the exported CSV layout, **update the fixture and tests together** — tests should reflect the contract the code supports, not the live API CSV.

## Adding a new test

1. Prefer testing the smallest function possible.
2. Name: `test_<function>_<behavior>` (e.g. `test_fetch_csv_retries_then_succeeds`).
3. Arrange → Act → Assert — no complex logic in the test.
4. Run `pytest tests -v` before commit.

## CI (pending)

When GitHub Actions exists, minimum:

```yaml
- run: pip install -e ".[dev]"
- run: pytest tests -v
```

No API secrets in CI.
