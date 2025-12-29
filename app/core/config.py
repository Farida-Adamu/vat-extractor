from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Application
    APP_NAME: str = "VAT Document Extractor"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False

    # API Settings
    API_PREFIX: str = "/api/v1"
    ALLOWED_ORIGINS: List[str] = ["*"]

    # File Upload Settings
    MAX_FILE_SIZE_MB: int = 10
    ALLOWED_FILE_TYPES: List[str] = [".pdf", ".PDF"]
    UPLOAD_DIR: str = "/tmp/vat_uploads"

    # Security
    API_KEY: str = ""
    SECRET_KEY: str = "change-this-in-production"
    ENABLE_AUTH: bool = False

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 60

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # "json" or "text"

    # PDF Processing
    OCR_ENABLED: bool = False
    EXTRACTION_TIMEOUT_SECONDS: int = 30

    # Database (for future use)
    DATABASE_URL: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
