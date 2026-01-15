"""SQLAlchemy модель для записей цен."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import DECIMAL, BigInteger, Index, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Базовый класс для всех SQLAlchemy моделей."""

    pass


class PriceRecord(Base):
    """
    Модель записи цены для хранения цен криптовалют.

    Attributes:
        id: Автоинкрементный первичный ключ
        ticker: Идентификатор валютной пары (например, "btc_usd", "eth_usd")
        price: Значение цены с точностью до 8 знаков после запятой
        timestamp: UNIX timestamp в секундах, когда цена была получена
        created_at: Timestamp вставки в базу данных
    """

    __tablename__ = "price_records"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(20), nullable=False)
    price: Mapped[Decimal] = mapped_column(DECIMAL(20, 8), nullable=False)
    timestamp: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC), nullable=False)

    __table_args__ = (
        Index("idx_ticker", "ticker"),
        Index("idx_timestamp", "timestamp"),
        Index("idx_ticker_timestamp", "ticker", "timestamp"),
    )

    def __repr__(self) -> str:
        """Строковое представление PriceRecord."""
        return (
            f"PriceRecord(id={self.id}, ticker='{self.ticker}', "
            f"price={self.price}, timestamp={self.timestamp})"
        )
