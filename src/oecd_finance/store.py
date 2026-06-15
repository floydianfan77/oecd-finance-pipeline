"""SQLite store for OECD government finance facts."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

class StoreError(RuntimeError):
    """Raised when SQLite init or load fails."""

def init_db(db_path: Path) -> None:
    """Initialize the SQLite database."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS gov_expenditure_facts (
                country TEXT NOT NULL,
                expenditure_function TEXT NOT NULL,
                unit TEXT NOT NULL,
                year INTEGER NOT NULL,
                value REAL
            )
            """
        )
        conn.commit()

def load_facts(db_path: Path, facts: pd.DataFrame) -> int:
    """Load the DataFrame into the SQLite database."""
    expected = {"country", "expenditure_function", "unit", "year", "value"}
    if not expected.issubset(facts.columns):
        missing = expected - set(facts.columns)
        raise StoreError(f"Facts DataFrame missing columns: {sorted(missing)}")
    init_db(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute("DELETE FROM gov_expenditure_facts")
        facts.to_sql("gov_expenditure_facts", conn, if_exists="append", index=False)
        conn.commit()
    return len(facts)