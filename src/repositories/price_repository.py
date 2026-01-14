"""Repository layer for price record database operations."""

import logging
from typing import List, Optional

from sqlalchemy.exc import DatabaseError, IntegrityError, OperationalError
from sqlalchemy.orm import Session

from src.models.price_record import PriceRecord

logger = logging.getLogger(__name__)


class PriceRepository:
    """
    Repository for price record database operations.
    
    This class provides an abstraction layer over database operations
    for price records, handling errors and providing a clean interface
    for data access.
    """

    def __init__(self, db_session: Session):
        """
        Initialize repository with database session.
        
        Args:
            db_session: SQLAlchemy database session
        """
        self.db_session = db_session

    def save_price(self, price_record: PriceRecord) -> PriceRecord:
        """
        Save a price record to database.
        
        Args:
            price_record: PriceRecord to save
            
        Returns:
            Saved PriceRecord with generated ID
            
        Raises:
            DatabaseError: When save operation fails
        """
        try:
            self.db_session.add(price_record)
            self.db_session.commit()
            self.db_session.refresh(price_record)
            logger.info(
                f"Saved price record: ticker={price_record.ticker}, "
                f"price={price_record.price}, timestamp={price_record.timestamp}"
            )
            return price_record
        except IntegrityError as e:
            self.db_session.rollback()
            logger.error(f"Integrity error saving price record: {e}")
            raise DatabaseError(
                f"Failed to save price record due to integrity constraint: {e}",
                params=None,
                orig=e,
            )
        except OperationalError as e:
            self.db_session.rollback()
            logger.error(f"Operational error saving price record: {e}")
            raise DatabaseError(
                f"Failed to save price record due to database error: {e}",
                params=None,
                orig=e,
            )
        except Exception as e:
            self.db_session.rollback()
            logger.error(f"Unexpected error saving price record: {e}")
            raise DatabaseError(
                f"Failed to save price record: {e}",
                params=None,
                orig=e,
            )

    def get_all_by_ticker(self, ticker: str) -> List[PriceRecord]:
        """
        Get all price records for a ticker.
        
        Args:
            ticker: Currency pair identifier (e.g., "btc_usd", "eth_usd")
            
        Returns:
            List of PriceRecord objects, ordered by timestamp ascending
            
        Raises:
            DatabaseError: When query operation fails
        """
        try:
            records = (
                self.db_session.query(PriceRecord)
                .filter(PriceRecord.ticker == ticker)
                .order_by(PriceRecord.timestamp.asc())
                .all()
            )
            logger.debug(f"Retrieved {len(records)} records for ticker={ticker}")
            return records
        except OperationalError as e:
            logger.error(f"Operational error querying price records: {e}")
            raise DatabaseError(
                f"Failed to query price records: {e}",
                params=None,
                orig=e,
            )
        except Exception as e:
            logger.error(f"Unexpected error querying price records: {e}")
            raise DatabaseError(
                f"Failed to query price records: {e}",
                params=None,
                orig=e,
            )

    def get_latest_by_ticker(self, ticker: str) -> Optional[PriceRecord]:
        """
        Get the most recent price record for a ticker.
        
        Args:
            ticker: Currency pair identifier (e.g., "btc_usd", "eth_usd")
            
        Returns:
            Most recent PriceRecord or None if no records exist
            
        Raises:
            DatabaseError: When query operation fails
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
                    f"Retrieved latest record for ticker={ticker}: "
                    f"price={record.price}, timestamp={record.timestamp}"
                )
            else:
                logger.debug(f"No records found for ticker={ticker}")
            return record
        except OperationalError as e:
            logger.error(f"Operational error querying latest price: {e}")
            raise DatabaseError(
                f"Failed to query latest price: {e}",
                params=None,
                orig=e,
            )
        except Exception as e:
            logger.error(f"Unexpected error querying latest price: {e}")
            raise DatabaseError(
                f"Failed to query latest price: {e}",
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
        Get price records filtered by ticker and date range.
        
        Args:
            ticker: Currency pair identifier (e.g., "btc_usd", "eth_usd")
            start_date: Start timestamp (UNIX seconds), inclusive. None means no lower bound
            end_date: End timestamp (UNIX seconds), inclusive. None means no upper bound
            
        Returns:
            List of PriceRecord objects within the date range, ordered by timestamp ascending
            
        Raises:
            DatabaseError: When query operation fails
        """
        try:
            query = self.db_session.query(PriceRecord).filter(
                PriceRecord.ticker == ticker
            )

            if start_date is not None:
                query = query.filter(PriceRecord.timestamp >= start_date)

            if end_date is not None:
                query = query.filter(PriceRecord.timestamp <= end_date)

            records = query.order_by(PriceRecord.timestamp.asc()).all()

            logger.debug(
                f"Retrieved {len(records)} records for ticker={ticker} "
                f"with date range: start={start_date}, end={end_date}"
            )
            return records
        except OperationalError as e:
            logger.error(f"Operational error querying price records by date range: {e}")
            raise DatabaseError(
                f"Failed to query price records by date range: {e}",
                params=None,
                orig=e,
            )
        except Exception as e:
            logger.error(f"Unexpected error querying price records by date range: {e}")
            raise DatabaseError(
                f"Failed to query price records by date range: {e}",
                params=None,
                orig=e,
            )
