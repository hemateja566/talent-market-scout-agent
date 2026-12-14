"""Environment configuration for the Talent Market Scout Agent.

Copy `.env.example` to `.env` and fill in your own values. Never commit `.env`.
"""

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # LLM provider: "gemini" or "openai"
    llm_provider: str = Field(default="gemini", alias="LLM_PROVIDER")

    # LLM API keys (only one needed depending on provider)
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")

    # Adzuna jobs API
    adzuna_app_id: str | None = Field(default=None, alias="ADZUNA_APP_ID")
    adzuna_app_key: str | None = Field(default=None, alias="ADZUNA_APP_KEY")
    adzuna_country: str = Field(default="in", alias="ADZUNA_COUNTRY")  # default India (Hyderabad etc.)

    # Search defaults
    default_target_count: int = Field(default=50, alias="DEFAULT_TARGET_COUNT")
    max_broadening_retries: int = Field(default=2, alias="MAX_BROADENING_RETRIES")

    # Confidence thresholds
    high_confidence_min_postings: int = Field(default=30, alias="HIGH_CONFIDENCE_MIN_POSTINGS")
    medium_confidence_min_postings: int = Field(default=10, alias="MEDIUM_CONFIDENCE_MIN_POSTINGS")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"


settings = Settings()
