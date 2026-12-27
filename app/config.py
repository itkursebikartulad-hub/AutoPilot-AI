
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "AutoPilot AI"
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "sqlite:///./autopilot.db"
    ADMIN_TOKEN: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
