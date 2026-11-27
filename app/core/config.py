from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Customers API"
    database_url: str = "postgresql+psycopg://customers:customers@localhost:5432/customers"


@lru_cache
def get_settings() -> Settings:
    return Settings()
