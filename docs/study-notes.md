# Study notes — Python syntax and patterns in this project

Reference for **Python concepts this project actually uses**. Does not replace official documentation.

Related: [devlog.md](devlog.md) · [testing.md](testing.md) · [architecture.md](architecture.md)

---

## Index

1. [`with` — context managers](#1-with--context-managers)
2. [`Mock` and `patch` — testing without network](#2-mock-and-patch--testing-without-network)
3. [`pytest.raises` — testing exceptions](#3-pytestraises--testing-exceptions)
4. [`tmp_path` — temporary directory in tests](#4-tmp_path--temporary-directory-in-tests)
5. [`pathlib.Path` — file paths](#5-pathlibpath--file-paths)
6. [Fixtures and test constants](#6-fixtures-and-test-constants)
7. [Type hints in tests](#7-type-hints-in-tests)
8. [`pydantic-settings` — configuration via `.env`](#8-pydantic-settings--configuration-via-env)
9. [Logging](#9-logging)
10. [Custom exceptions](#10-custom-exceptions)
11. [Quick map: test → concept](#11-quick-map-test--concept)

---

## 1. `with` — context managers

### What it is

`with` is the **context manager statement** syntax (PEP 343). It ensures **setup** is followed by **teardown**, even when an exception occurs.

### Technical protocol

Objects used in `with` implement:

| Method | When | Role |
|--------|------|------|
| `__enter__(self)` | Block entry | Setup; return value bound to `as variable` |
| `__exit__(self, exc_type, exc_val, exc_tb)` | Block exit | Teardown; restore state |

Conceptual equivalent:

```python
_manager = EXPR
_val = _manager.__enter__()
try:
    # with body
finally:
    _manager.__exit__(exc_type, exc_val, exc_tb)
```

### Where it appears in this project

**Tests — `patch` as context manager** (`tests/test_pipeline.py`):

```python
with patch("oecd_finance.extract.requests.get", return_value=mock_response) as mock_get:
    result = fetch_csv(...)
# requests.get is restored here
```

**SQLite** (`tests/test_pipeline.py`, line 62):

```python
with sqlite3.connect(db_path) as conn:
    count = conn.execute("SELECT COUNT(*) FROM gov_expenditure_facts").fetchone()[0]
# connection closed automatically
```

### Nested `with`

Each `with` stacks context managers (LIFO on exit):

```python
with patch("...requests.get") as mock_get:
    with patch("...sleep") as mock_sleep:
        fetch_csv(...)
```

Exit order: `sleep` first, then `requests.get`.

---

## 2. `Mock` and `patch` — testing without network

### Why mock

`fetch_csv` calls `requests.get` (real network). In unit tests we replace the external dependency with a **controlled object** to test only our logic.

### `Mock()`

Creates a fake object that accepts arbitrary attributes:

```python
mock_response = Mock()
mock_response.ok = True
mock_response.text = "STRUCTURE,header\nDATAFLOW,data"
```

Mimics what `fetch_csv` reads from a real HTTP response: `.ok`, `.text`, `.status_code`.

### `patch(path, ...)`

Temporarily replaces a name in the **namespace where it was imported**:

```python
# Correct — patch where requests.get is USED
patch("oecd_finance.extract.requests.get", ...)

# Avoid — generic patch may not affect modules that already imported it
patch("requests.get", ...)
```

| Parameter | Effect |
|-----------|--------|
| `return_value=x` | Every call returns `x` |
| `side_effect=[a, b, c]` | 1st call → `a`, 2nd → `b`, 3rd → `c` |
| `as mock_get` | Exposes mock for asserts (`call_count`, arguments) |

### Useful mock asserts

```python
mock_get.assert_called_once_with("https://example.com/data", timeout=30)
mock_get.call_count == 3
mock_sleep.call_count == 2
```

### Tests that use mocks

| Test | File | Simulates |
|------|------|-----------|
| `test_fetch_csv_returns_text_when_api_succeeds` | `test_pipeline.py:67` | HTTP 200 |
| `test_fetch_csv_raises_extract_error_on_http_failure` | `test_pipeline.py:79` | HTTP 503 |
| `test_fetch_csv_retries_then_succeeds` | `test_pipeline.py:121` | 503, 503, success + `sleep` |
| `test_fetch_csv_raises_after_max_attempts` | `test_pipeline.py:146` | 503 until attempts exhausted |

---

## 3. `pytest.raises` — testing exceptions

Verifies a block **raises** the expected exception:

```python
with pytest.raises(ExtractError, match="503"):
    fetch_csv("https://example.com/data", timeout=10)
```

- **`ExtractError`** — exception type (exact match or subclass).
- **`match="503"`** — regex on error message (optional but useful).

Used in:

- `test_fetch_csv_raises_extract_error_on_http_failure`
- `test_run_transform_quarantines_invalid_raw_csv` (`TransformError`, match `"STRUCTURE"`)
- `test_fetch_csv_raises_after_max_attempts`

---

## 4. `tmp_path` — temporary directory in tests

Built-in pytest fixture: creates a **unique directory per test**, deleted afterward.

```python
def test_load_facts_writes_rows(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"
    rows_loaded = load_facts(db_path, facts)
```

Why use it:

- Does not write to real `data/oecd_finance.db`.
- Parallel tests do not collide.
- Automatic cleanup.

Tests using `tmp_path`: `test_load_facts_writes_rows`, `test_move_to_quarantine_...`, `test_run_transform_quarantines_...`.

---

## 5. `pathlib.Path` — file paths

Replaces strings + `os.path` with path objects:

```python
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
csv_path = FIXTURES_DIR / "sample_oecd.csv"
raw_dir.mkdir()
raw_csv.write_text("not,valid\n", encoding="utf-8")
dest.with_suffix(".reason.txt")
quarantine_dir.glob("oecd_gov_cofog_bad_*.csv")
```

| Operation | Project example |
|-----------|-----------------|
| Join segments | `tmp_path / "raw"` |
| Create directory | `raw_dir.mkdir()` |
| Write file | `write_text(..., encoding="utf-8")` |
| Change extension | `.with_suffix(".reason.txt")` |
| Glob pattern | `.glob("oecd_gov_cofog_bad_*.csv")` |
| Exists? | `raw_csv.exists()` |

Used in most modules: `extract.py`, `transform.py`, `quarantine.py`, tests.

---

## 6. Fixtures and test constants

### CSV fixture

`tests/fixtures/sample_oecd.csv` — minimal CSV with OECD header + 3 `DATAFLOW` rows. Avoids real downloads in transform tests.

### `FIXTURES_DIR`

```python
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
```

`__file__` = path to this test file; `.parent / "fixtures"` = sibling folder, regardless of where you run `pytest`.

---

## 7. Type hints in tests

```python
def test_load_facts_writes_rows(tmp_path: Path) -> None:
```

- **`tmp_path: Path`** — documents that pytest injects a `Path`.
- **`-> None`** — test function returns nothing useful (only asserts or exceptions).

In production code, `from __future__ import annotations` defers type evaluation (allows forward references without quotes).

---

## 8. `pydantic-settings` — configuration via `.env`

`src/oecd_finance/config.py`:

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="OECD_",
        env_file=str(PROJECT_ROOT / ".env"),
    )
    api_url: str = ""
    database_path: Path = Field(default=PROJECT_ROOT / "data" / "oecd_finance.db")
    ...
```

- Fields map to env vars: `api_url` → `OECD_API_URL`.
- Paths are relative to **`PROJECT_ROOT`** (repo root), not cwd.
- Types converted automatically (`Path`, `int`, `float`).
- Full details: [configuration.md](configuration.md).

Global instance: `settings = Settings()`.

---

## 9. Logging

`log_config.py` — `setup_logging()` sets format and level.

In modules:

```python
logger = logging.getLogger(__name__)
logger.info("extract started")
logger.warning("fetch attempt %d/%d failed: ...", attempt, max_attempts, ...)
logger.error("extract failed: %s", exc)  # in cli.py
```

- **`__name__`** — module name in logs (`oecd_finance.extract`, etc.).
- **`%s`, `%d` placeholders** — lazy formatting (string built only if level is enabled).

CLI calls `setup_logging()` once in `main()`; errors exit with `SystemExit(1)`.

---

## 10. Custom exceptions

| Class | Module | When |
|-------|--------|------|
| `ExtractError` | `extract.py` | API, empty URL, HTTP error |
| `TransformError` | `transform.py` | Invalid CSV, missing columns |
| `StoreError` | `store.py` | SQLite write failure |
| `QuarantineError` | `quarantine.py` | Failed to move file to DLQ |

All inherit from `RuntimeError` — group **domain** pipeline errors (distinct from generic `ValueError`).

Pattern in `cli.py`:

```python
except ExtractError as exc:
    logger.error("extract failed: %s", exc)
    raise SystemExit(1) from None
```

`from None` suppresses chained traceback in CLI output (cleaner message for the user).

---

## 11. Quick map: test → concept

| Test | Main concepts |
|------|---------------|
| `test_read_raw_csv_reads_fixture` | `Path`, CSV fixture, `assert` |
| `test_ensure_csv_format_*` | pure function, strings, no I/O |
| `test_normalize_facts_*` | pandas, fixture |
| `test_load_facts_writes_rows` | `tmp_path`, SQLite, `with connect` |
| `test_fetch_csv_returns_text_*` | `Mock`, `patch`, `return_value` |
| `test_fetch_csv_raises_*` | `Mock`, `pytest.raises`, `match` |
| `test_move_to_quarantine_*` | `tmp_path`, `Path.write_text`, filesystem |
| `test_run_transform_quarantines_*` | `pytest.raises`, DLQ, `glob` |
| `test_fetch_csv_retries_*` | `side_effect`, mock `sleep`, `call_count` |

---

## How to study with this doc

1. Open the test in your editor.
2. Read the matching section here.
3. Run a single test: `pytest tests/test_pipeline.py::test_fetch_csv_retries_then_succeeds -v`
4. (Optional) Break something on purpose (e.g. change `call_count == 3` to `4`) and read pytest's failure message.

When FastAPI is added, pydantic response models and `TestClient` will get a new section here.
