"""Configuration management using Pydantic Settings."""

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration settings loaded from environment variables."""

    # Database configuration
    DATABASE_URL: str = Field(
        ...,
        description="PostgreSQL database connection URL",
        examples=["postgresql://user:password@localhost:5432/dbname"],
    )

    # Celery configuration
    CELERY_BROKER_URL: str = Field(
        ...,
        description="Redis broker URL for Celery",
        examples=["redis://localhost:6379/0"],
    )

    # Deribit API configuration
    DERIBIT_BASE_URL: str = Field(
        default="https://www.deribit.com/api/v2",
        description="Base URL for Deribit API",
    )

    DERIBIT_TIMEOUT: int = Field(
        default=10,
        description="Timeout in seconds for Deribit API requests",
        ge=1,
        le=60,
    )

    # Application configuration
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Logging level for the application",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        """Validate that DATABASE_URL is not empty and has proper format."""
        if not v or not v.strip():
            raise ValueError("DATABASE_URL cannot be empty")
        if not v.startswith(("postgresql://", "postgres://")):
            raise ValueError(
                "DATABASE_URL must start with 'postgresql://' or 'postgres://'"
            )
        return v

    @field_validator("CELERY_BROKER_URL")
    @classmethod
    def validate_celery_broker_url(cls, v: str) -> str:
        """Validate that CELERY_BROKER_URL is not empty and has proper format."""
        if not v or not v.strip():
            raise ValueError("CELERY_BROKER_URL cannot be empty")
        if not v.startswith("redis://"):
            raise ValueError("CELERY_BROKER_URL must start with 'redis://'")
        return v

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate that LOG_LEVEL is a valid logging level."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(
                f"LOG_LEVEL must be one of {valid_levels}, got '{v}'"
            )
        return v_upper


def get_settings() -> Settings:
    """
    Get application settings instance.
    
    This function creates and returns a Settings instance.
    It can be used for dependency injection in FastAPI.
    
    Returns:
        Settings: Application configuration settings
    """
    return Settings()
