"""Extract OECD data from API or local CSV."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import logging
from time import perf_counter, sleep
# download data from OCDE API
import requests
# read URL from .env file
from oecd_finance.config import Settings

logger = logging.getLogger(__name__)

class ExtractError(RuntimeError):
    """Raised when the OECD API call or local save fails."""

def ensure_csv_format(url: str) -> str:
    if "format=" in url:
        return url
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}format=csvfilewithlabels"

def fetch_csv(
    url: str,
    *,
    timeout: int,
    max_attempts: int = 1,
    retry_backoff_seconds: float = 0,
) -> str:
    last_error: ExtractError | requests.RequestException | None = None

    for attempt in range(1, max_attempts + 1):
        try:
            response = requests.get(url, timeout=timeout)
            if not response.ok:
                raise ExtractError(f"OECD API returned HTTP {response.status_code}")
            return response.text
        except (ExtractError, requests.RequestException) as exc:
            last_error = exc
            if attempt >= max_attempts:
                break
            logger.warning(
                "fetch attempt %d/%d failed: %s — retrying in %.1fs",
                attempt,
                max_attempts,
                exc,
                retry_backoff_seconds,
            )
            sleep(retry_backoff_seconds)

    if isinstance(last_error, ExtractError):
        raise last_error
    if last_error is not None:
        raise ExtractError(f"OECD API request failed: {last_error}") from last_error
    raise ExtractError("OECD API request failed with no error details")

def save_raw_csv(content: str, raw_dir: Path) -> Path:
    raw_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = raw_dir / f"oecd_gov_cofog_{stamp}.csv"
    out_path.write_bytes(content.encode("utf-8"))
    return out_path

def run_extract(settings: Settings) -> Path:
    started = perf_counter()
    if not settings.api_url.strip():
        raise ExtractError("OECD API URL is exmpty - set it in .env")

    logger.info("extract started")
    url = ensure_csv_format(settings.api_url.strip())
    content = fetch_csv(
        url,
        timeout=settings.request_timeout_seconds,
        max_attempts=settings.extract_max_attempts,
        retry_backoff_seconds=settings.extract_retry_backoff_seconds,
    )
    logger.info("download complete bytes=%d", len(content))
    path = save_raw_csv(content, settings.raw_dir)
    elapsed = perf_counter() - started
    logger.info("extract finished path=%s elapsed_seconds=%.2f", path, elapsed)
    return path

