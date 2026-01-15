"""Настройка и конфигурация приложения FastAPI."""

import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator, Dict

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import prices
from src.config import get_settings
from src.database import initialize_database

# Настройка логирования
settings = get_settings()
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Менеджер контекста жизненного цикла для приложения FastAPI.

    Обрабатывает события запуска и остановки приложения.

    Args:
        app: Экземпляр приложения FastAPI
    """
    # Запуск
    logger.info("Запуск API трекера цен Deribit...")

    try:
        # Инициализация базы данных
        engine = initialize_database()
        app.state.db_engine = engine
        logger.info("База данных успешно инициализирована")
    except Exception as e:
        logger.error(f"Не удалось инициализировать базу данных: {e}")
        raise

    logger.info("Запуск приложения завершен")

    yield

    # Остановка
    logger.info("Остановка API трекера цен Deribit...")

    if hasattr(app.state, "db_engine"):
        app.state.db_engine.dispose()
        logger.info("Подключения к базе данных закрыты")

    logger.info("Остановка приложения завершена")


# Создание приложения FastAPI
app = FastAPI(
    title="API трекера цен Deribit",
    description="REST API для запроса данных о ценах криптовалют с биржи Deribit",
    version="1.0.0",
    lifespan=lifespan,
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене укажите разрешенные источники
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключение роутеров
app.include_router(prices.router, prefix="/api/v1", tags=["prices"])


@app.get("/health", tags=["health"])
async def health_check() -> Dict[str, str]:
    """
    Эндпоинт проверки здоровья.

    Returns:
        Dict со статусом здоровья
    """
    return {
        "status": "healthy",
        "service": "deribit-price-tracker",
        "version": "1.0.0",
    }


@app.get("/health/detailed", tags=["health"])
async def detailed_health_check() -> Dict[str, Any]:
    """
    Детальная проверка здоровья всех компонентов.

    Returns:
        Dict с детальным статусом здоровья
    """
    from src.database import check_database_connection

    health_status: Dict[str, Any] = {
        "status": "healthy",
        "service": "deribit-price-tracker",
        "version": "1.0.0",
        "components": {},
    }

    # Проверить базу данных
    try:
        db_healthy = check_database_connection(app.state.db_engine)
        db_status: Dict[str, str] = {
            "status": "healthy" if db_healthy else "unhealthy",
            "message": "Database connection OK" if db_healthy else "Database connection failed",
        }
        health_status["components"]["database"] = db_status
    except Exception as e:
        db_status_error: Dict[str, str] = {
            "status": "unhealthy",
            "message": f"Database check failed: {str(e)}",
        }
        health_status["components"]["database"] = db_status_error
        health_status["status"] = "unhealthy"

    return health_status


@app.get("/", tags=["health"])
async def root() -> Dict[str, str]:
    """
    Корневой эндпоинт для проверки здоровья.

    Returns:
        Dict с простым ответом о проверке здоровья
    """
    return {
        "status": "healthy",
        "service": "Трекер цен Deribit API",
        "version": "1.0.0",
    }
