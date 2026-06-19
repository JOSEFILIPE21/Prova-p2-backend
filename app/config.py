from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "API de Produtos"
    app_version: str = "1.0.0"
    database_url: str = "postgresql://postgres:postgres@127.0.0.1:5434/produtos_db"
    test_database_url: str = "postgresql://postgres:postgres@127.0.0.1:5433/produtos_test"


@lru_cache
def get_settings() -> Settings:
    return Settings()
