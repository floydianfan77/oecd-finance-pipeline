"""Application settings."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="OECD_",
        extra="ignore",
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
    )

    api_url: str = ""
    database_path: Path = Field(default=PROJECT_ROOT / "data" / "oecd_finance.db")
    raw_dir: Path = Field(default=PROJECT_ROOT / "data" / "raw")
    processed_dir: Path = Field(default=PROJECT_ROOT / "data" / "processed")
    quarantine_dir: Path = Field(default=PROJECT_ROOT / "data" / "quarantine")
    request_timeout_seconds: int = Field(default=120, ge=10)
    extract_max_attempts: int = Field(default=4, ge=1)
    extract_retry_backoff_seconds: float = Field(default=2.0, ge=0)

settings = Settings()
