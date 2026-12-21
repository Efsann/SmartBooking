from functools import lru_cache
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

BAKU = ZoneInfo("Asia/Baku")
REVISION = "0003"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    app_origin: str = "http://127.0.0.1:5173"
    business_slug: str = Field(default="smartbooking", pattern=r"^[a-z0-9-]{1,63}$")
    database_url: SecretStr | None = None
    db_host: str = "127.0.0.1"
    db_port: int = 5432
    db_name: str = "smartbooking"
    db_user: str = "smartbooking"
    db_password: SecretStr | None = None
    db_sslmode: str = "disable"
    db_sslrootcert: str | None = None
    session_hours: int = Field(default=8, ge=1, le=24)
    telegram_bot_token: SecretStr | None = None
    telegram_chat_id: str | None = None

    @property
    def production(self):
        return self.environment == "production"

    @model_validator(mode="after")
    def validate_deployment(self):
        if self.environment not in {"development", "test", "production"}:
            raise ValueError("unsupported environment")
        origin = urlsplit(self.app_origin)
        if (origin.scheme not in {"http", "https"} or not origin.hostname or origin.path
                or origin.query or origin.fragment or origin.username or origin.password):
            raise ValueError("APP_ORIGIN must be an origin without a trailing slash")
        if self.production:
            if origin.scheme != "https" or self.database_url or not self.db_password:
                raise ValueError("production requires HTTPS and managed DB settings")
            if self.db_sslmode != "verify-full" or not self.db_sslrootcert:
                raise ValueError("production requires verify-full database TLS")
        if bool(self.telegram_bot_token) != bool(self.telegram_chat_id):
            raise ValueError("Telegram token and chat ID must be configured together")
        return self

    def connection_url(self):
        if self.database_url:
            return self.database_url.get_secret_value()
        query = {"sslmode": self.db_sslmode, "connect_timeout": "5"}
        if self.db_sslrootcert:
            query["sslrootcert"] = self.db_sslrootcert
        return URL.create(
            "postgresql+psycopg", username=self.db_user,
            password=self.db_password.get_secret_value() if self.db_password else None,
            host=self.db_host, port=self.db_port, database=self.db_name, query=query,
        )


@lru_cache
def settings():
    return Settings()
