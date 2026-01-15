"""Задачи Celery для периодического получения цен."""

import logging
from typing import Any, Dict, List

import httpx

from src.celery_app import celery_app
from src.config import get_settings
from src.database import get_engine, get_session_factory
from src.models.price_record import PriceRecord
from src.repositories.price_repository import PriceRepository

logger = logging.getLogger(__name__)

# Настроенные тикеры для получения
CONFIGURED_TICKERS: List[str] = ["btc_usd", "eth_usd"]


def fetch_price_from_deribit(ticker: str, base_url: str, timeout: int) -> Dict[str, Any]:
    """
    Получить цену из Deribit API синхронно.

    Args:
        ticker: Валютная пара для получения (например, "btc_usd", "eth_usd")
        base_url: Базовый URL Deribit API
        timeout: Таймаут запроса в секундах

    Returns:
        Dict с данными о цене

    Raises:
        Exception: Когда API запрос не удался
    """
    url = f"{base_url}/public/get_index_price"
    params = {"index_name": ticker}

    with httpx.Client(timeout=timeout) as client:
        response = client.get(url, params=params)
        response.raise_for_status()

        data = response.json()
        if "result" not in data:
            raise ValueError(f"Неверный ответ API: {data}")

        result = data["result"]
        
        # Deribit возвращает timestamp в микросекундах на верхнем уровне (поле usIn)
        # Конвертировать из микросекунд в миллисекунды, затем в секунды
        timestamp_us = data.get("usIn", 0)
        timestamp_seconds = timestamp_us // 1000000 if timestamp_us else 0
        
        return {
            "ticker": ticker,
            "price": result["index_price"],
            "timestamp": timestamp_seconds,
        }


def fetch_and_store_single_price(ticker: str) -> None:
    """
    Получить и сохранить цену для одного тикера синхронно.

    Args:
        ticker: Валютная пара для получения (например, "btc_usd", "eth_usd")

    Raises:
        Exception: Когда операция получения или сохранения не удалась
    """
    settings = get_settings()

    # Создать сессию базы данных
    engine = get_engine()
    SessionFactory = get_session_factory(engine)
    session = SessionFactory()

    try:
        # Получить цену из API
        price_data = fetch_price_from_deribit(
            ticker=ticker,
            base_url=settings.DERIBIT_BASE_URL,
            timeout=settings.DERIBIT_TIMEOUT,
        )

        # Создать запись о цене
        price_record = PriceRecord(
            ticker=price_data["ticker"],
            price=price_data["price"],
            timestamp=price_data["timestamp"],
        )

        # Сохранить в базу данных
        repository = PriceRepository(db_session=session)
        repository.save_price(price_record)

        logger.info(f"Успешно получена и сохранена цена для {ticker}: " f"${price_data['price']}")

    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@celery_app.task(  # type: ignore[misc]
    name="fetch_crypto_prices",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def fetch_crypto_prices(self: Any) -> Dict[str, Any]:
    """
    Задача Celery для получения цен всех настроенных тикеров.

    Эта задача выполняется периодически (каждые 60 секунд) и получает текущую
    индексную цену для каждого настроенного тикера криптовалюты из Deribit API.
    Цены сохраняются в базе данных PostgreSQL.

    Задача обрабатывает ошибки корректно - если получение не удается для одного тикера,
    она продолжает с остальными тикерами. Успех/неудача каждого тикера
    логируется и возвращается в результате.

    Returns:
        dict: Словарь с результатами тикеров и сводкой
    """
    logger.info(f"Начало периодического получения цен для тикеров: {CONFIGURED_TICKERS}")

    results: Dict[str, Dict[str, Any]] = {}
    successful_count = 0
    failed_count = 0

    for ticker in CONFIGURED_TICKERS:
        try:
            logger.info(f"Получение цены для {ticker}")

            # Получить и сохранить цену синхронно
            fetch_and_store_single_price(ticker)

            results[ticker] = {
                "success": True,
                "error": None,
            }
            successful_count += 1

        except Exception as e:
            error_msg = str(e)
            results[ticker] = {
                "success": False,
                "error": error_msg,
            }
            failed_count += 1
            logger.error(f"Не удалось получить цену для {ticker}: {error_msg}")

    # Подготовить сводку
    summary = {
        "success": failed_count == 0,
        "results": results,
        "total": len(CONFIGURED_TICKERS),
        "successful": successful_count,
        "failed": failed_count,
    }

    logger.info(
        f"Завершено периодическое получение цен: "
        f"{successful_count}/{len(CONFIGURED_TICKERS)} успешно, "
        f"{failed_count} неудачно"
    )

    return summary
