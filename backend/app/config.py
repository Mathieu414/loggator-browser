from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    loggator_username: str = "7"
    loggator_password: str = ""
    db_path: str = "private_events.db"

    # Single shared password gating the frontend/API (basic auth, no user accounts)
    app_password: str = ""
    # Signs session cookies. If left blank, a random one is generated at
    # process start - fine for local dev, but existing sessions won't
    # survive a restart. Set explicitly for anything longer-lived.
    session_secret: str = ""
    # Only send the session cookie over HTTPS. Keep False for local http
    # dev; set True once this is deployed behind TLS.
    cookie_secure: bool = False
    # Comma-separated list of origins allowed to call the API with credentials
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
