from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central, validated configuration.

    Values come from environment variables (and an optional .env file).
    A missing SECRET_KEY fails fast at startup rather than at first request.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Security
    secret_key: str
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/bookstore"
    db_echo: bool = False

    # Rate limiting
    rate_limit: int = 10
    window: int = 60
    auth_rate_limit: int = 5
    auth_window: int = 300

    # CORS (comma-separated origins, or "*")
    cors_allow_origins: str = "*"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

# Backward-compatible module-level constants (existing imports rely on these).
SECRET_KEY = settings.secret_key
DATABASE_URL = settings.database_url
DB_ECHO = settings.db_echo
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes
REFRESH_TOKEN_EXPIRE_DAYS = settings.refresh_token_expire_days
RATE_LIMIT = settings.rate_limit
WINDOW = settings.window
AUTH_RATE_LIMIT = settings.auth_rate_limit
AUTH_WINDOW = settings.auth_window

PUBLIC_PATHS = {
    '/docs',
    '/openapi.json',
    '/redoc',
    '/',
    '/health',
    '/ready',
}
