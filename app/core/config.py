from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Web Pentest Toolbox"
    app_env: str = "local"
    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/web_pentest_toolbox"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
