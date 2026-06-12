"""
Pydantic-settings based config - reads from .env automatically.
Never hardcode credentials. Access everything via get_settings().
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Groq
    GROQ_API_KEY: str = "changeme"

    # LLM
    LLM_MODEL: str = "llama-3.3-70b-versatile"
    LLM_FALLBACK_MODEL: str = "llama-3.1-8b-instant"
    LLM_TEMPERATURE: float = 0.0
    LLM_MAX_RETRIES: int = 3

    # Webhook
    WEBHOOK_URL: str = "https://api.adfluencehub.local/v1/workflows/update"
    WEBHOOK_TIMEOUT: int = 10

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_BASE_URL: str = "http://localhost:8000"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
