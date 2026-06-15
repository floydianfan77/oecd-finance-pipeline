"""Transform raw OECD SDMX CSV into normalized facts."""

from __future__ import annotations

import logging
from pathlib import Path
from time import perf_counter

import pandas as pd

from oecd_finance.quarantine import move_to_quarantine

logger = logging.getLogger(__name__)

class TransformError(RuntimeError):
    """Raised when raw CSV parsing or normalization fails."""

def latest_raw_csv(raw_dir: Path) -> Path:
    """Return the latest raw CSV file in the given directory."""
    files = sorted(raw_dir.glob("oecd_gov_cofog_*.csv"))
    if not files:
        raise TransformError(f"No raw CSV files found in {raw_dir}")
    return files[-1]

def read_raw_csv(raw_csv: Path) -> pd.DataFrame:
    """Read the raw CSV file into a pandas DataFrame."""
    df = pd.read_csv(raw_csv)
    if "STRUCTURE" not in df.columns:
        raise TransformError(f"Unexpected CSV format (missing STRUCTURE column): {raw_csv}")
    df = df[df["STRUCTURE"] == "DATAFLOW"].copy()
    if df.empty:
        raise TransformError(f"No DATAFLOW rows found in {raw_csv}")
    return df

def normalize_facts(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize the facts in the given DataFrame."""
    column_map = {
        "Reference area": "country",
        "Expenditure": "expenditure_function",
        "Unit of measure": "unit",
        "TIME_PERIOD": "year",        # era "Time period"
        "OBS_VALUE": "value",         # era "Observation value"
    }

    missing = [col for col in column_map if col not in df.columns]
    if missing:
        raise TransformError(f"Missing expected columns: {missing}")

    facts = df[list(column_map.keys())].rename(columns=column_map).copy()
    facts["year"] = pd.to_numeric(facts["year"], errors="coerce").astype("Int64")
    facts["value"] = pd.to_numeric(facts["value"], errors="coerce")
    return facts

def run_transform(raw_dir: Path, quarantine_dir: Path) -> pd.DataFrame:
    started = perf_counter()
    logger.info("transform started raw_dir=%s", raw_dir)
    raw_csv = latest_raw_csv(raw_dir)
    logger.info("using raw csv path=%s", raw_csv)

    try:
        df = read_raw_csv(raw_csv)
    except TransformError as exc:
        move_to_quarantine(raw_csv, quarantine_dir, str(exc))
        raise

    logger.info("raw rows=%d", len(df))

    try:
        facts = normalize_facts(df)
    except TransformError as exc:
        move_to_quarantine(raw_csv, quarantine_dir, str(exc))
        raise

    elapsed = perf_counter() - started
    logger.info(
        "transform finished facts_rows=%d elapsed_seconds=%.2f",
        len(facts),
        elapsed,
    )
    return facts