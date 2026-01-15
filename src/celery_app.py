"""Конфигурация и настройка приложения Celery."""

import logging
from celery import Celery

from src.config import get_settings

logger = logging.getLogger(__name__)

# Получить настройки приложения
settings = get_settings()

# Создать приложение Celery
celery_app = Celery(
    "deribit_price_tracker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_BROKER_URL,  # Использовать Redis как бэкенд результатов
    include=["src.tasks"],  # Автоматически обнаруживать задачи из модуля src.tasks
)

# Настроить Celery
celery_app.conf.update(
    # Сериализация задач
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Настройки выполнения задач
    task_track_started=True,
    task_time_limit=300,  # Жесткий лимит 5 минут
    task_soft_time_limit=240,  # Мягкий лимит 4 минуты
    # Политика повторов
    task_acks_late=True,  # Подтверждать задачу после завершения
    task_reject_on_worker_lost=True,
    task_default_retry_delay=60,  # Повторить через 60 секунд
    task_max_retries=3,
    # Настройки воркера
    worker_prefetch_multiplier=1,  # Получать по одной задаче за раз
    worker_max_tasks_per_child=1000,  # Перезапускать воркер после 1000 задач
    # Настройки бэкенда результатов
    result_expires=3600,  # Результаты истекают через 1 час
    result_persistent=True,
    # Расписание Beat - периодические задачи
    beat_schedule={
        "fetch-crypto-prices-every-minute": {
            "task": "fetch_crypto_prices",
            "schedule": 60.0,  # Запускать каждые 60 секунд
            "options": {
                "expires": 55,  # Задача истекает через 55 секунд (до следующего запуска)
                "time_limit": 50,  # Жесткий лимит времени 50 секунд
            },
        },
    },
)

logger.info("Приложение Celery успешно настроено")
