"""Unit tests for configuration management."""

import pytest
from pydantic import ValidationError

from src.config import Settings


def test_settings_with_valid_config():
    """Test Settings initialization with valid configuration."""
    settings = Settings(
        DATABASE_URL="postgresql://user:pass@localhost:5432/db",
        CELERY_BROKER_URL="redis://localhost:6379/0",
    )
    
    assert settings.DATABASE_URL == "postgresql://user:pass@localhost:5432/db"
    assert settings.CELERY_BROKER_URL == "redis://localhost:6379/0"
    assert settings.DERIBIT_BASE_URL == "https://www.deribit.com/api/v2"
    assert settings.LOG_LEVEL == "INFO"
    assert settings.DERIBIT_TIMEOUT == 10


def test_settings_missing_database_url():
    """Test Settings validation fails when DATABASE_URL is missing."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            CELERY_BROKER_URL="redis://localhost:6379/0",
            _env_file=None  # Prevent loading from .env file
        )
    
    errors = exc_info.value.errors()
    assert any(error["loc"] == ("DATABASE_URL",) for error in errors)


def test_settings_missing_celery_broker_url():
    """Test Settings validation fails when CELERY_BROKER_URL is missing."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            DATABASE_URL="postgresql://user:pass@localhost:5432/db",
            _env_file=None  # Prevent loading from .env file
        )
    
    errors = exc_info.value.errors()
    assert any(error["loc"] == ("CELERY_BROKER_URL",) for error in errors)


def test_settings_invalid_database_url_format():
    """Test Settings validation fails with invalid DATABASE_URL format."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            DATABASE_URL="mysql://user:pass@localhost:3306/db",
            CELERY_BROKER_URL="redis://localhost:6379/0",
        )
    
    errors = exc_info.value.errors()
    assert any(
        error["loc"] == ("DATABASE_URL",) and "postgresql" in str(error["msg"]).lower()
        for error in errors
    )


def test_settings_invalid_celery_broker_url_format():
    """Test Settings validation fails with invalid CELERY_BROKER_URL format."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            DATABASE_URL="postgresql://user:pass@localhost:5432/db",
            CELERY_BROKER_URL="amqp://localhost:5672",
        )
    
    errors = exc_info.value.errors()
    assert any(
        error["loc"] == ("CELERY_BROKER_URL",) and "redis" in str(error["msg"]).lower()
        for error in errors
    )


def test_settings_invalid_log_level():
    """Test Settings validation fails with invalid LOG_LEVEL."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            DATABASE_URL="postgresql://user:pass@localhost:5432/db",
            CELERY_BROKER_URL="redis://localhost:6379/0",
            LOG_LEVEL="INVALID",
        )
    
    errors = exc_info.value.errors()
    assert any(error["loc"] == ("LOG_LEVEL",) for error in errors)


def test_settings_log_level_case_insensitive():
    """Test LOG_LEVEL is converted to uppercase."""
    settings = Settings(
        DATABASE_URL="postgresql://user:pass@localhost:5432/db",
        CELERY_BROKER_URL="redis://localhost:6379/0",
        LOG_LEVEL="debug",
    )
    
    assert settings.LOG_LEVEL == "DEBUG"


def test_settings_custom_deribit_base_url():
    """Test Settings accepts custom DERIBIT_BASE_URL."""
    settings = Settings(
        DATABASE_URL="postgresql://user:pass@localhost:5432/db",
        CELERY_BROKER_URL="redis://localhost:6379/0",
        DERIBIT_BASE_URL="https://test.deribit.com/api/v2",
    )
    
    assert settings.DERIBIT_BASE_URL == "https://test.deribit.com/api/v2"


def test_settings_custom_deribit_timeout():
    """Test Settings accepts custom DERIBIT_TIMEOUT within valid range."""
    settings = Settings(
        DATABASE_URL="postgresql://user:pass@localhost:5432/db",
        CELERY_BROKER_URL="redis://localhost:6379/0",
        DERIBIT_TIMEOUT=30,
    )
    
    assert settings.DERIBIT_TIMEOUT == 30


def test_settings_deribit_timeout_out_of_range():
    """Test Settings validation fails with DERIBIT_TIMEOUT out of range."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            DATABASE_URL="postgresql://user:pass@localhost:5432/db",
            CELERY_BROKER_URL="redis://localhost:6379/0",
            DERIBIT_TIMEOUT=100,
        )
    
    errors = exc_info.value.errors()
    assert any(error["loc"] == ("DERIBIT_TIMEOUT",) for error in errors)
