from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://storeintel:storeintel@localhost:5432/storeintel"
    database_url_sync: str = "postgresql+psycopg://storeintel:storeintel@localhost:5432/storeintel"
    redis_url: str = "redis://localhost:6379/0"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    log_level: str = "INFO"
    environment: str = "development"
    data_dir: Path = Path(__file__).resolve().parents[2] / "data"
    conversion_window_minutes: int = 5
    stale_feed_threshold_minutes: int = 10
    dead_zone_threshold_minutes: int = 30
    heatmap_min_sessions: int = 20


@lru_cache
def get_settings() -> Settings:
    return Settings()
