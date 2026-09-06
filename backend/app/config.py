from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    loggator_username: str = "7"
    loggator_password: str = ""
    db_path: str = "private_events.db"


settings = Settings()
