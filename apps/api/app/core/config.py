"""Environment-driven configuration (spec §11, §16).

Every value here is read from the environment so swapping a deployment
target -- MinIO to S3, local Postgres to Neon -- is a configuration
change only, never an architectural one (spec §16.2).
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"

    database_url: str = "postgresql+psycopg://paperlint:paperlint@localhost:5432/paperlint"
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret: str = "change-me"
    jwt_refresh_secret: str = "change-me-too"
    jwt_access_ttl_minutes: int = 15
    jwt_refresh_ttl_days: int = 30

    s3_endpoint_url: str = "http://localhost:9000"
    s3_bucket: str = "paperlint-uploads"
    s3_access_key: str = "paperlint"
    s3_secret_key: str = "paperlint-dev-secret"
    s3_region: str = "us-east-1"

    engine_version: str = "0.1.0"

    llm_provider: str = "none"
    llm_api_key: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
