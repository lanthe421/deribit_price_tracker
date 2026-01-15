"""Асинхронный клиент для Deribit API."""

import asyncio
import logging
from decimal import Decimal
from typing import List, Optional

import aiohttp
from pydantic import BaseModel, Field


logger = logging.getLogger(__name__)

# Поддерживаемые тикеры
SUPPORTED_TICKERS: List[str] = ["btc_usd", "eth_usd"]

# Настройки retry
MAX_RETRIES = 3
RETRY_DELAY = 1.0  # секунды


class IndexPrice(BaseModel):
    """Модель данных для ответа индексной цены."""

    ticker: str = Field(..., description="Идентификатор валютной пары")
    price: Decimal = Field(..., description="Значение индексной цены")
    timestamp: int = Field(..., description="UNIX timestamp в миллисекундах")


class DeribitAPIError(Exception):
    """Исключение, возникающее при неудаче запроса к Deribit API."""

    pass


class DeribitClient:
    """
    Асинхронный клиент для получения цен криптовалют из Deribit API.

    Этот клиент использует aiohttp для неблокирующих HTTP запросов и поддерживает
    пул соединений для эффективного использования ресурсов.

    Attributes:
        base_url: Базовый URL для Deribit API
        timeout: Таймаут запроса в секундах
        session: aiohttp ClientSession для HTTP запросов
    """

    def __init__(self, base_url: str, timeout: int = 10):
        """
        Инициализировать клиент Deribit.

        Args:
            base_url: Базовый URL для Deribit API (например, "https://www.deribit.com/api/v2")
            timeout: Таймаут в секундах для HTTP запросов (по умолчанию: 10)
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self._session: Optional[aiohttp.ClientSession] = None
        logger.info(f"Инициализирован DeribitClient с base_url={base_url}, timeout={timeout}s")

    @property
    def session(self) -> aiohttp.ClientSession:
        """
        Получить или создать aiohttp ClientSession.

        Returns:
            aiohttp.ClientSession: Активная HTTP сессия
        """
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(timeout=self.timeout)
            logger.debug("Создана новая aiohttp ClientSession")
        return self._session

    async def get_index_price(self, ticker: str) -> IndexPrice:
        """
        Получить индексную цену для конкретного тикера из Deribit API.

        Args:
            ticker: Валютная пара (например, "btc_usd", "eth_usd")

        Returns:
            IndexPrice: Объект, содержащий тикер, цену и timestamp

        Raises:
            DeribitAPIError: Когда API запрос не удался или возвращает неверные данные
            ValueError: Когда формат тикера неверный
        """
        if not ticker or not ticker.strip():
            raise ValueError("Тикер не может быть пустым")

        # Конвертировать тикер в формат Deribit (btc_usd -> btc_usd)
        ticker_lower = ticker.lower().strip()

        # Проверить поддерживаемые тикеры
        if ticker_lower not in SUPPORTED_TICKERS:
            raise ValueError(
                f"Неподдерживаемый тикер: {ticker_lower}. " f"Поддерживаемые: {SUPPORTED_TICKERS}"
            )

        # Построить эндпоинт API
        endpoint = f"{self.base_url}/public/get_index_price"
        params = {"index_name": ticker_lower}

        logger.debug(f"Получение индексной цены для ticker={ticker_lower}")

        for attempt in range(MAX_RETRIES):
            try:
                async with self.session.get(endpoint, params=params) as response:
                    # Проверить HTTP статус
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"Deribit API вернул статус {response.status}: {error_text}")
                        raise DeribitAPIError(f"HTTP {response.status}: {error_text}")

                    # Парсить JSON ответ
                    data = await response.json()

                    # Проверить структуру ответа
                    if "result" not in data:
                        logger.error(f"Неверная структура ответа: {data}")
                        raise DeribitAPIError(
                            "Неверная структура ответа: отсутствует поле 'result'"
                        )

                    result = data["result"]

                    # Извлечь цену и timestamp
                    if "index_price" not in result:
                        logger.error(f"Отсутствует 'index_price' в result: {result}")
                        raise DeribitAPIError("Неверный ответ: отсутствует поле 'index_price'")

                    # Deribit возвращает timestamp в микросекундах на верхнем уровне (поле usIn)
                    # Конвертировать из микросекунд в миллисекунды
                    timestamp_us = data.get("usIn", 0)
                    timestamp_ms = timestamp_us // 1000 if timestamp_us else 0

                    # Создать объект IndexPrice
                    index_price = IndexPrice(
                        ticker=ticker_lower,
                        price=Decimal(str(result["index_price"])),
                        timestamp=timestamp_ms,
                    )

                    logger.info(
                        f"Успешно получена цена для {ticker_lower}: "
                        f"${index_price.price} на timestamp {timestamp_ms}"
                    )

                    return index_price

            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                if attempt < MAX_RETRIES - 1:
                    logger.warning(
                        f"Попытка {attempt + 1} не удалась для {ticker_lower}: {e}. "
                        f"Повтор через {RETRY_DELAY} секунд..."
                    )
                    await asyncio.sleep(RETRY_DELAY)
                    continue
                else:
                    logger.error(f"Все попытки исчерпаны для {ticker_lower}: {e}")
                    raise DeribitAPIError(f"Ошибка сети после {MAX_RETRIES} попыток: {e}") from e
            except (KeyError, ValueError, TypeError) as e:
                logger.error(f"Ошибка парсинга ответа для {ticker_lower}: {e}")
                raise DeribitAPIError(f"Неверный формат ответа: {e}") from e

        # Этот код никогда не должен выполниться
        raise DeribitAPIError("Неожиданная ошибка в retry логике")

    async def close(self) -> None:
        """
        Закрыть HTTP сессию и очистить ресурсы.

        Этот метод должен быть вызван, когда клиент больше не нужен,
        для правильного освобождения ресурсов соединения.
        """
        if self._session and not self._session.closed:
            await self._session.close()
            logger.info("Закрыта HTTP сессия DeribitClient")
