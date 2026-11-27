from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Customers API"
    database_url: str = "postgresql+psycopg://customers:customers@localhost:5432/customers"
    # Sin valor, los endpoints protegidos responden 503 (fail closed).
    api_key: SecretStr | None = None
    rate_limit_requests: int = Field(default=5, gt=0)
    rate_limit_window_seconds: int = Field(default=60, gt=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
