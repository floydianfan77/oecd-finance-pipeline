"""CLI entry point."""

from __future__ import annotations

import argparse
import logging

from oecd_finance.config import settings
from oecd_finance.extract import ExtractError, run_extract
from oecd_finance.load import run_load
from oecd_finance.log_config import setup_logging
from oecd_finance.store import StoreError
from oecd_finance.transform import TransformError

logger = logging.getLogger(__name__)


def main() -> None:
    setup_logging()
    parser = argparse.ArgumentParser(description="OECD government finance ETL pipeline")
    parser.add_argument("--extract", action="store_true", help="Fetch data from OECD API")
    parser.add_argument("--load", action="store_true", help="Transform and load into SQLite")
    parser.add_argument("--dry-run", action="store_true", help="Parse only; do not write to DB")
    args = parser.parse_args()

    if not args.extract and not args.load:
        parser.print_help()
        return

    if args.extract:
        try:
            run_extract(settings)
        except ExtractError as exc:
            logger.error("extract failed: %s", exc)
            raise SystemExit(1) from None

    if args.load:
        try:
            run_load(settings, dry_run=args.dry_run)
        except (TransformError, StoreError) as exc:
            logger.error("load failed: %s", exc)
            raise SystemExit(1) from None


if __name__ == "__main__":
    main()