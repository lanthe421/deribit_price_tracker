"""Celery application configuration and setup."""

import logging
from celery import Celery
from kombu import serialization

from src.config import get_settings

logger = logging.getLogger(__name__)

# Get application settings
settings = get_settings()

# Create Celery application
celery_app = Celery(
    "deribit_price_tracker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_BROKER_URL,  # Use Redis as result backend
    include=["src.tasks"],  # Auto-discover tasks from src.tasks module
)

# Configure Celery
celery_app.conf.update(
    # Task serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Task execution settings
    task_track_started=True,
    task_time_limit=300,  # 5 minutes hard limit
    task_soft_time_limit=240,  # 4 minutes soft limit
    
    # Retry policy
    task_acks_late=True,  # Acknowledge task after completion
    task_reject_on_worker_lost=True,
    task_default_retry_delay=60,  # Retry after 60 seconds
    task_max_retries=3,
    
    # Worker settings
    worker_prefetch_multiplier=1,  # Fetch one task at a time
    worker_max_tasks_per_child=1000,  # Restart worker after 1000 tasks
    
    # Result backend settings
    result_expires=3600,  # Results expire after 1 hour
    result_persistent=True,
    
    # Beat schedule - periodic tasks
    beat_schedule={
        "fetch-crypto-prices-every-minute": {
            "task": "fetch_crypto_prices",
            "schedule": 60.0,  # Run every 60 seconds
            "options": {
                "expires": 55,  # Task expires after 55 seconds (before next run)
                "time_limit": 50,  # Hard time limit of 50 seconds
            },
        },
    },
)

logger.info("Celery application configured successfully")
