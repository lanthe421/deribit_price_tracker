"""SQLAlchemy model for price records."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import DECIMAL, BigInteger, Index, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    pass


class PriceRecord(Base):
    """
    Price record model for storing cryptocurrency prices.
    
    Attributes:
        id: Auto-incrementing primary key
        ticker: Currency pair identifier (e.g., "btc_usd", "eth_usd")
        price: Price value with 8 decimal places precision
        timestamp: UNIX timestamp in seconds when price was fetched
        created_at: Database insertion timestamp
    """

    __tablename__ = "price_records"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(20), nullable=False)
    price: Mapped[Decimal] = mapped_column(DECIMAL(20, 8), nullable=False)
    timestamp: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC), nullable=False
    )

    __table_args__ = (
        Index("idx_ticker", "ticker"),
        Index("idx_timestamp", "timestamp"),
        Index("idx_ticker_timestamp", "ticker", "timestamp"),
    )

    def __repr__(self) -> str:
        """String representation of PriceRecord."""
        return (
            f"PriceRecord(id={self.id}, ticker='{self.ticker}', "
            f"price={self.price}, timestamp={self.timestamp})"
        )
