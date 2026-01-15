"""Управление конфигурацией с использованием Pydantic Settings."""

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки конфигурации приложения, загружаемые из переменных окружения."""

    # Конфигурация базы данных
    DATABASE_URL: str = Field(
        ...,
        description="URL подключения к базе данных PostgreSQL",
        examples=["postgresql://user:password@localhost:5432/dbname"],
    )

    # Конфигурация Celery
    CELERY_BROKER_URL: str = Field(
        ...,
        description="URL брокера Redis для Celery",
        examples=["redis://localhost:6379/0"],
    )

    # Конфигурация Deribit API
    DERIBIT_BASE_URL: str = Field(
        default="https://www.deribit.com/api/v2",
        description="Базовый URL для Deribit API",
    )

    DERIBIT_TIMEOUT: int = Field(
        default=10,
        description="Таймаут в секундах для запросов к Deribit API",
        ge=1,
        le=60,
    )

    # Конфигурация приложения
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Уровень логирования для приложения",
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
        """Проверить, что DATABASE_URL не пустой и имеет правильный формат."""
        if not v or not v.strip():
            raise ValueError("DATABASE_URL не может быть пустым")
        if not v.startswith(("postgresql://", "postgres://")):
            raise ValueError("DATABASE_URL должен начинаться с 'postgresql://' или 'postgres://'")
        return v

    @field_validator("CELERY_BROKER_URL")
    @classmethod
    def validate_celery_broker_url(cls, v: str) -> str:
        """Проверить, что CELERY_BROKER_URL не пустой и имеет правильный формат."""
        if not v or not v.strip():
            raise ValueError("CELERY_BROKER_URL не может быть пустым")
        if not v.startswith("redis://"):
            raise ValueError("CELERY_BROKER_URL должен начинаться с 'redis://'")
        return v

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Проверить, что LOG_LEVEL является допустимым уровнем логирования."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"LOG_LEVEL должен быть одним из {valid_levels}, получен '{v}'")
        return v_upper


# Глобальный экземпляр настроек
_settings: Settings | None = None


def get_settings() -> Settings:
    """
    Получить экземпляр настроек приложения.

    Эта функция создает и возвращает экземпляр Settings.
    Использует паттерн singleton для избежания повторного чтения переменных окружения.

    Returns:
        Settings: Настройки конфигурации приложения
    """
    global _settings
    if _settings is None:
        _settings = Settings()  # type: ignore[call-arg]
    return _settings
