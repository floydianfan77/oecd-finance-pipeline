"""Move rejected raw CSV files to quarantine (DLQ)."""

from __future__ import annotations

import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)


class QuarantineError(RuntimeError):
    """Raised when a file cannot be moved to quarantine."""


def move_to_quarantine(raw_csv: Path, quarantine_dir: Path, reason: str) -> Path:
    quarantine_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest_csv = quarantine_dir / f"{raw_csv.stem}_{stamp}{raw_csv.suffix}"
    dest_reason = dest_csv.with_suffix(".reason.txt")

    try:
        shutil.move(str(raw_csv), str(dest_csv))
    except OSError as exc:
        raise QuarantineError(f"Failed to quarantine {raw_csv}: {exc}") from exc

    dest_reason.write_text(reason.strip() + "\n", encoding="utf-8")
    logger.warning("quarantined raw csv path=%s reason=%s", dest_csv, reason)
    return dest_csv