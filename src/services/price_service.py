"""Слой сервисов для операций с ценами."""

import logging
from typing import List, Optional

from src.clients.deribit_client import DeribitClient, DeribitAPIError
from src.models.price_record import PriceRecord
from src.repositories.price_repository import PriceRepository

logger = logging.getLogger(__name__)


class ServiceError(Exception):
    """Исключение, возникающее при неудаче операции сервиса."""

    pass


class PriceService:
    """
    Слой сервисов для операций с ценами.

    Этот класс координирует между клиентом Deribit API и слоем репозитория,
    реализуя бизнес-логику для получения и запроса цен криптовалют.

    Attributes:
        repository: PriceRepository для операций с базой данных
        deribit_client: DeribitClient для операций API
    """

    def __init__(self, repository: PriceRepository, deribit_client: DeribitClient):
        """
        Инициализировать сервис с репозиторием и API клиентом.

        Args:
            repository: Экземпляр PriceRepository для операций с базой данных
            deribit_client: Экземпляр DeribitClient для операций API
        """
        self.repository = repository
        self.deribit_client = deribit_client
        logger.info("Инициализирован PriceService")

    async def fetch_and_store_price(self, ticker: str) -> PriceRecord:
        """
        Получить цену из Deribit и сохранить в базе данных.

        Этот метод получает текущую индексную цену для тикера из Deribit API
        и сохраняет её в базе данных. Он конвертирует timestamp из миллисекунд
        в секунды для хранения.

        Args:
            ticker: Валютная пара для получения (например, "btc_usd", "eth_usd")

        Returns:
            Сохраненная PriceRecord с сгенерированным ID

        Raises:
            ServiceError: Когда операция получения или сохранения не удалась
        """
        try:
            # Получить цену из Deribit API
            logger.debug(f"Получение цены для ticker={ticker}")
            index_price = await self.deribit_client.get_index_price(ticker)

            # Конвертировать timestamp из миллисекунд в секунды
            timestamp_seconds = index_price.timestamp // 1000

            # Создать запись цены
            price_record = PriceRecord(
                ticker=index_price.ticker,
                price=index_price.price,
                timestamp=timestamp_seconds,
            )

            # Сохранить в базе данных
            logger.debug(f"Сохранение записи цены для ticker={ticker}")
            saved_record = self.repository.save_price(price_record)

            logger.info(
                f"Успешно получена и сохранена цена для {ticker}: "
                f"${saved_record.price} на timestamp {saved_record.timestamp}"
            )

            return saved_record

        except DeribitAPIError as e:
            logger.error(f"Не удалось получить цену из Deribit API для {ticker}: {e}")
            raise ServiceError(f"Не удалось получить цену из API: {e}") from e
        except Exception as e:
            logger.error(f"Не удалось получить и сохранить цену для {ticker}: {e}")
            raise ServiceError(f"Не удалось получить и сохранить цену: {e}") from e

    def get_all_prices(self, ticker: str) -> List[PriceRecord]:
        """
        Получить все исторические цены для тикера.

        Args:
            ticker: Идентификатор валютной пары (например, "btc_usd", "eth_usd")

        Returns:
            Список всех объектов PriceRecord для тикера, упорядоченный по timestamp

        Raises:
            ServiceError: Когда операция запроса не удалась
        """
        try:
            logger.debug(f"Получение всех цен для ticker={ticker}")
            records = self.repository.get_all_by_ticker(ticker)
            logger.info(f"Получено {len(records)} записей цен для {ticker}")
            return records
        except Exception as e:
            logger.error(f"Не удалось получить все цены для {ticker}: {e}")
            raise ServiceError(f"Не удалось получить цены: {e}") from e

    def get_latest_price(self, ticker: str) -> Optional[PriceRecord]:
        """
        Получить последнюю цену для тикера.

        Args:
            ticker: Идентификатор валютной пары (например, "btc_usd", "eth_usd")

        Returns:
            Самая последняя PriceRecord или None если записи не существуют

        Raises:
            ServiceError: Когда операция запроса не удалась
        """
        try:
            logger.debug(f"Получение последней цены для ticker={ticker}")
            record = self.repository.get_latest_by_ticker(ticker)
            if record:
                logger.info(
                    f"Получена последняя цена для {ticker}: "
                    f"${record.price} на timestamp {record.timestamp}"
                )
            else:
                logger.info(f"Записи цен для {ticker} не найдены")
            return record
        except Exception as e:
            logger.error(f"Не удалось получить последнюю цену для {ticker}: {e}")
            raise ServiceError(f"Не удалось получить последнюю цену: {e}") from e

    def get_prices_by_date_range(
        self,
        ticker: str,
        start_date: Optional[int] = None,
        end_date: Optional[int] = None,
    ) -> List[PriceRecord]:
        """
        Получить цены с фильтром по диапазону дат.

        Args:
            ticker: Идентификатор валютной пары (например, "btc_usd", "eth_usd")
            start_date: Начальный timestamp (UNIX секунды), включительно.
                None означает без нижней границы
            end_date: Конечный timestamp (UNIX секунды), включительно.
                None означает без верхней границы

        Returns:
            Список объектов PriceRecord в диапазоне дат, упорядоченный по timestamp

        Raises:
            ServiceError: Когда операция запроса не удалась
        """
        try:
            logger.debug(
                f"Получение цен для ticker={ticker} "
                f"с диапазоном дат: start={start_date}, end={end_date}"
            )
            records = self.repository.get_by_ticker_and_date_range(ticker, start_date, end_date)
            logger.info(f"Получено {len(records)} записей цен для {ticker} в диапазоне дат")
            return records
        except Exception as e:
            logger.error(f"Не удалось получить цены по диапазону дат для {ticker}: {e}")
            raise ServiceError(f"Не удалось получить цены по диапазону дат: {e}") from e
