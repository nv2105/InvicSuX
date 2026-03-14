from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = Field(default='InvicSuX CoreInventory API', alias='APP_NAME')
    environment: str = Field(default='development', alias='ENVIRONMENT')
    api_v1_prefix: str = Field(default='/api/v1', alias='API_V1_PREFIX')
    secret_key: str = Field(alias='SECRET_KEY')
    access_token_expire_minutes: int = Field(default=30, alias='ACCESS_TOKEN_EXPIRE_MINUTES')
    refresh_token_expire_days: int = Field(default=7, alias='REFRESH_TOKEN_EXPIRE_DAYS')
    otp_expire_minutes: int = Field(default=10, alias='OTP_EXPIRE_MINUTES')
    max_login_attempts: int = Field(default=5, alias='MAX_LOGIN_ATTEMPTS')
    account_lock_minutes: int = Field(default=15, alias='ACCOUNT_LOCK_MINUTES')
    allowed_cors_origins_raw: str = Field(default='http://localhost:4200', alias='ALLOWED_CORS_ORIGINS')
    postgres_server: str = Field(default='localhost', alias='POSTGRES_SERVER')
    postgres_port: int = Field(default=5433, alias='POSTGRES_PORT')
    postgres_user: str = Field(default='postgres', alias='POSTGRES_USER')
    postgres_password: str = Field(default='postgres', alias='POSTGRES_PASSWORD')
    postgres_db: str = Field(default='invicsux', alias='POSTGRES_DB')
    database_url_override: str | None = Field(default=None, alias='DATABASE_URL')
    otp_debug_mode: bool = Field(default=True, alias='OTP_DEBUG_MODE')

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / '.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore',
    )

    @property
    def allowed_cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_cors_origins_raw.split(',') if origin.strip()]

    @property
    def database_url(self) -> str:
        if self.database_url_override:
            return self.database_url_override
        return (
            f'postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}'
            f'@{self.postgres_server}:{self.postgres_port}/{self.postgres_db}'
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
