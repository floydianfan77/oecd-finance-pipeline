"""Pipeline tests"""

from pathlib import Path
import sqlite3
from unittest.mock import Mock, patch

import pytest

from oecd_finance.extract import ExtractError, ensure_csv_format, fetch_csv
from oecd_finance.quarantine import move_to_quarantine
from oecd_finance.store import load_facts
from oecd_finance.transform import TransformError, normalize_facts, read_raw_csv, run_transform

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def test_read_raw_csv_reads_fixture():
    csv_path = FIXTURES_DIR / "sample_oecd.csv"
    df = read_raw_csv(csv_path)

    assert len(df) == 3
    assert "Reference area" in df.columns
    assert df.iloc[0]["Reference area"] == "United States"

def test_ensure_csv_format_adds_parameter_when_missing():
    url = "https://example.com?startPeriod=2020"
    result = ensure_csv_format(url)
    assert result == "https://example.com?startPeriod=2020&format=csvfilewithlabels"


def test_ensure_csv_format_keeps_url_when_parameter_exists():
    url = "https://example.com?format=csvfilewithlabels"
    assert ensure_csv_format(url) == url


def test_normalize_facts_returns_clean_columns():
    csv_path = FIXTURES_DIR / "sample_oecd.csv"
    raw_df = read_raw_csv(csv_path)
    facts = normalize_facts(raw_df)

    assert list(facts.columns) == [
        "country",
        "expenditure_function",
        "unit", 
        "year"
        , "value"
    ]
    assert len(facts) == 3
    assert facts.iloc[0]["country"] == "United States"
    assert facts.iloc[0]["expenditure_function"] == "Environmental protection"
    assert facts.iloc[0]["year"] == 2020

def test_load_facts_writes_rows(tmp_path: Path) -> None:
    csv_path = FIXTURES_DIR / "sample_oecd.csv"
    facts = normalize_facts(read_raw_csv(csv_path))

    db_path = tmp_path / "test.db"
    rows_loaded = load_facts(db_path, facts)

    assert rows_loaded == 3

    with sqlite3.connect(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM gov_expenditure_facts").fetchone()[0]

    assert count == 3

def test_fetch_csv_returns_text_when_api_succeeds():
    mock_response = Mock()
    mock_response.ok = True
    mock_response.text = "STRUCTURE,header\nDATAFLOW,data"

    with patch("oecd_finance.extract.requests.get", return_value=mock_response) as mock_get:
        result = fetch_csv("https://example.com/data", timeout=30)

    assert result == "STRUCTURE,header\nDATAFLOW,data"
    mock_get.assert_called_once_with("https://example.com/data", timeout=30)


def test_fetch_csv_raises_extract_error_on_http_failure():
    mock_response = Mock()
    mock_response.ok = False
    mock_response.status_code = 503

    with patch("oecd_finance.extract.requests.get", return_value=mock_response):
        with pytest.raises(ExtractError, match="503"):
            fetch_csv("https://example.com/data", timeout=10)

def test_move_to_quarantine_moves_file_and_writes_reason(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    quarantine_dir = tmp_path / "quarantine"
    raw_dir.mkdir()
    raw_csv = raw_dir / "oecd_gov_cofog_bad.csv"
    raw_csv.write_text("not,valid\n", encoding="utf-8")

    dest = move_to_quarantine(raw_csv, quarantine_dir, "missing STRUCTURE column")

    assert not raw_csv.exists()
    assert dest.exists()
    assert dest.parent == quarantine_dir
    reason_file = dest.with_suffix(".reason.txt")
    assert reason_file.exists()
    assert reason_file.read_text(encoding="utf-8") == "missing STRUCTURE column\n"


def test_run_transform_quarantines_invalid_raw_csv(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    quarantine_dir = tmp_path / "quarantine"
    raw_dir.mkdir()
    bad_csv = raw_dir / "oecd_gov_cofog_bad.csv"
    bad_csv.write_text("col1,col2\n1,2\n", encoding="utf-8")

    with pytest.raises(TransformError, match="STRUCTURE"):
        run_transform(raw_dir, quarantine_dir)

    assert not bad_csv.exists()
    quarantined_files = list(quarantine_dir.glob("oecd_gov_cofog_bad_*.csv"))
    assert len(quarantined_files) == 1
    reason_file = quarantined_files[0].with_suffix(".reason.txt")
    assert reason_file.exists()

def test_fetch_csv_retries_then_succeeds():
    fail_response = Mock()
    fail_response.ok = False
    fail_response.status_code = 503
    ok_response = Mock()
    ok_response.ok = True
    ok_response.text = "STRUCTURE,ok"

    with patch(
        "oecd_finance.extract.requests.get",
        side_effect=[fail_response, fail_response, ok_response],
    ) as mock_get:
        with patch("oecd_finance.extract.sleep") as mock_sleep:
            result = fetch_csv(
                "https://example.com/data",
                timeout=10,
                max_attempts=3,
                retry_backoff_seconds=2,
            )

    assert result == "STRUCTURE,ok"
    assert mock_get.call_count == 3
    assert mock_sleep.call_count == 2


def test_fetch_csv_raises_after_max_attempts():
    fail_response = Mock()
    fail_response.ok = False
    fail_response.status_code = 503

    with patch("oecd_finance.extract.requests.get", return_value=fail_response):
        with patch("oecd_finance.extract.sleep"):
            with pytest.raises(ExtractError, match="503"):
                fetch_csv(
                    "https://example.com/data",
                    timeout=10,
                    max_attempts=3,
                    retry_backoff_seconds=1,
                )