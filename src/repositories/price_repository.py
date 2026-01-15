"""Слой репозитория для операций с базой данных записей цен."""

import logging
from typing import List, Optional

from sqlalchemy.exc import DatabaseError, IntegrityError, OperationalError
from sqlalchemy.orm import Session

from src.models.price_record import PriceRecord

logger = logging.getLogger(__name__)


class PriceRepository:
    """
    Репозиторий для операций с базой данных записей цен.

    Этот класс предоставляет слой абстракции над операциями базы данных
    для записей цен, обрабатывая ошибки и предоставляя чистый интерфейс
    для доступа к данным.
    """

    def __init__(self, db_session: Session):
        """
        Инициализировать репозиторий с сессией базы данных.

        Args:
            db_session: Сессия базы данных SQLAlchemy
        """
        self.db_session = db_session

    def save_price(self, price_record: PriceRecord) -> PriceRecord:
        """
        Сохранить запись цены в базу данных.

        Args:
            price_record: PriceRecord для сохранения

        Returns:
            Сохраненная PriceRecord с сгенерированным ID

        Raises:
            DatabaseError: Когда операция сохранения не удалась
        """
        try:
            self.db_session.add(price_record)
            self.db_session.commit()
            self.db_session.refresh(price_record)
            logger.info(
                f"Сохранена запись цены: ticker={price_record.ticker}, "
                f"price={price_record.price}, timestamp={price_record.timestamp}"
            )
            return price_record
        except IntegrityError as e:
            self.db_session.rollback()
            logger.error(f"Ошибка целостности при сохранении записи цены: {e}")
            raise DatabaseError(
                f"Не удалось сохранить запись цены из-за ограничения целостности: {e}",
                params=None,
                orig=e,
            )
        except OperationalError as e:
            self.db_session.rollback()
            logger.error(f"Операционная ошибка при сохранении записи цены: {e}")
            raise DatabaseError(
                f"Не удалось сохранить запись цены из-за ошибки базы данных: {e}",
                params=None,
                orig=e,
            )
        except Exception as e:
            self.db_session.rollback()
            logger.error(f"Неожиданная ошибка при сохранении записи цены: {e}")
            raise DatabaseError(
                f"Не удалось сохранить запись цены: {e}",
                params=None,
                orig=e,
            )

    def get_all_by_ticker(self, ticker: str) -> List[PriceRecord]:
        """
        Получить все записи цен для тикера.

        Args:
            ticker: Идентификатор валютной пары (например, "btc_usd", "eth_usd")

        Returns:
            Список объектов PriceRecord, упорядоченный по timestamp по возрастанию

        Raises:
            DatabaseError: Когда операция запроса не удалась
        """
        try:
            records = (
                self.db_session.query(PriceRecord)
                .filter(PriceRecord.ticker == ticker)
                .order_by(PriceRecord.timestamp.asc())
                .all()
            )
            logger.debug(f"Получено {len(records)} записей для ticker={ticker}")
            return records
        except OperationalError as e:
            logger.error(f"Операционная ошибка при запросе записей цен: {e}")
            raise DatabaseError(
                f"Не удалось запросить записи цен: {e}",
                params=None,
                orig=e,
            )
        except Exception as e:
            logger.error(f"Неожиданная ошибка при запросе записей цен: {e}")
            raise DatabaseError(
                f"Не удалось запросить записи цен: {e}",
                params=None,
                orig=e,
            )

    def get_latest_by_ticker(self, ticker: str) -> Optional[PriceRecord]:
        """
        Получить самую последнюю запись цены для тикера.

        Args:
            ticker: Идентификатор валютной пары (например, "btc_usd", "eth_usd")

        Returns:
            Самая последняя PriceRecord или None если записи не существуют

        Raises:
            DatabaseError: Когда операция запроса не удалась
        """
        try:
            record = (
                self.db_session.query(PriceRecord)
                .filter(PriceRecord.ticker == ticker)
                .order_by(PriceRecord.timestamp.desc())
                .first()
            )
            if record:
                logger.debug(
                    f"Получена последняя запись для ticker={ticker}: "
                    f"price={record.price}, timestamp={record.timestamp}"
                )
            else:
                logger.debug(f"Записи для ticker={ticker} не найдены")
            return record
        except OperationalError as e:
            logger.error(f"Операционная ошибка при запросе последней цены: {e}")
            raise DatabaseError(
                f"Не удалось запросить последнюю цену: {e}",
                params=None,
                orig=e,
            )
        except Exception as e:
            logger.error(f"Неожиданная ошибка при запросе последней цены: {e}")
            raise DatabaseError(
                f"Не удалось запросить последнюю цену: {e}",
                params=None,
                orig=e,
            )

    def get_by_ticker_and_date_range(
        self,
        ticker: str,
        start_date: Optional[int] = None,
        end_date: Optional[int] = None,
    ) -> List[PriceRecord]:
        """
        Получить записи цен с фильтром по тикеру и диапазону дат.

        Args:
            ticker: Идентификатор валютной пары (например, "btc_usd", "eth_usd")
            start_date: Начальный timestamp (UNIX секунды), включительно.
                None означает без нижней границы
            end_date: Конечный timestamp (UNIX секунды), включительно.
                None означает без верхней границы

        Returns:
            Список объектов PriceRecord в диапазоне дат,
            упорядоченный по timestamp по возрастанию

        Raises:
            DatabaseError: Когда операция запроса не удалась
        """
        try:
            query = self.db_session.query(PriceRecord).filter(PriceRecord.ticker == ticker)

            if start_date is not None:
                query = query.filter(PriceRecord.timestamp >= start_date)

            if end_date is not None:
                query = query.filter(PriceRecord.timestamp <= end_date)

            records = query.order_by(PriceRecord.timestamp.asc()).all()

            logger.debug(
                f"Получено {len(records)} записей для ticker={ticker} "
                f"с диапазоном дат: start={start_date}, end={end_date}"
            )
            return records
        except OperationalError as e:
            logger.error(f"Операционная ошибка при запросе записей цен по диапазону дат: {e}")
            raise DatabaseError(
                f"Не удалось запросить записи цен по диапазону дат: {e}",
                params=None,
                orig=e,
            )
        except Exception as e:
            logger.error(f"Неожиданная ошибка при запросе записей цен по диапазону дат: {e}")
            raise DatabaseError(
                f"Не удалось запросить записи цен по диапазону дат: {e}",
                params=None,
                orig=e,
            )
