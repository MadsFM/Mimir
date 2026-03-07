from functools import cached_property, lru_cache
from urllib.parse import quote_plus

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.jwt_options import JwtOptions


class Settings(BaseSettings):
    app_name: str = "Web Pentest Toolbox"
    app_env: str = "local"
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "mimir"
    db_user: str = "mimir_app"
    db_password: str = "change-me"
    database_url: str | None = None
    jwt_issuer: str = "mimir-api"
    jwt_audience: str = "mimir-client"
    jwt_signing_key: str = "dev-only-change-this-signing-key-to-at-least-32-characters"
    jwt_algorithm: str = "HS256"
    jwt_access_token_ttl_minutes: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    @field_validator("jwt_access_token_ttl_minutes")
    @classmethod
    def validate_jwt_ttl(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("JWT_ACCESS_TOKEN_TTL_MINUTES must be greater than 0")
        return value

    @field_validator("jwt_signing_key")
    @classmethod
    def validate_jwt_signing_key(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("JWT_SIGNING_KEY must be at least 32 characters")
        return value

    @property
    def sqlalchemy_database_url(self) -> str:
        if self.database_url:
            return self.database_url

        return (
            f"postgresql+psycopg://{quote_plus(self.db_user)}:{quote_plus(self.db_password)}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @cached_property
    def jwt_options(self) -> JwtOptions:
        return JwtOptions(
            issuer=self.jwt_issuer,
            audience=self.jwt_audience,
            signing_key=self.jwt_signing_key,
            algorithm=self.jwt_algorithm,
            access_token_ttl_minutes=self.jwt_access_token_ttl_minutes,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
