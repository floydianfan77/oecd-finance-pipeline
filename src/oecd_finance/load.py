"""Load transformed facts into SQLite."""

from __future__ import annotations

import logging

from oecd_finance.config import Settings
from oecd_finance.store import load_facts
from oecd_finance.transform import run_transform
from time import perf_counter

logger = logging.getLogger(__name__)


def run_load(settings: Settings, *, dry_run: bool = False) -> int:
    started = perf_counter()
    logger.info("load started dry_run=%s", dry_run)
    facts = run_transform(settings.raw_dir, settings.quarantine_dir)
    if dry_run:
        elapsed = perf_counter() - started
        logger.info(
            "load dry-run finished rows=%d elapsed_seconds=%.2f (not written)",
            len(facts),
            elapsed,
        )
        return len(facts)
    rows = load_facts(settings.database_path, facts)
    elapsed = perf_counter() - started
    logger.info(
        "load finished rows=%d db=%s elapsed_seconds=%.2f",
        rows,
        settings.database_path,
        elapsed,
    )
    return rows