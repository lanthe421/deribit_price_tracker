"""Service layer for price operations."""

import logging
from typing import List, Optional

from src.clients.deribit_client import DeribitClient, DeribitAPIError
from src.models.price_record import PriceRecord
from src.repositories.price_repository import PriceRepository

logger = logging.getLogger(__name__)


class ServiceError(Exception):
    """Exception raised when service operation fails."""

    pass


class PriceService:
    """
    Service layer for price operations.
    
    This class coordinates between the Deribit API client and the repository layer,
    implementing business logic for fetching and querying cryptocurrency prices.
    
    Attributes:
        repository: PriceRepository for database operations
        deribit_client: DeribitClient for API operations
    """

    def __init__(self, repository: PriceRepository, deribit_client: DeribitClient):
        """
        Initialize service with repository and API client.
        
        Args:
            repository: PriceRepository instance for database operations
            deribit_client: DeribitClient instance for API operations
        """
        self.repository = repository
        self.deribit_client = deribit_client
        logger.info("Initialized PriceService")

    async def fetch_and_store_price(self, ticker: str) -> PriceRecord:
        """
        Fetch price from Deribit and store in database.
        
        This method fetches the current index price for a ticker from the Deribit API
        and stores it in the database. It converts the timestamp from milliseconds
        to seconds for storage.
        
        Args:
            ticker: Currency pair to fetch (e.g., "btc_usd", "eth_usd")
            
        Returns:
            Stored PriceRecord with generated ID
            
        Raises:
            ServiceError: When fetch or store operation fails
        """
        try:
            # Fetch price from Deribit API
            logger.debug(f"Fetching price for ticker={ticker}")
            index_price = await self.deribit_client.get_index_price(ticker)
            
            # Convert timestamp from milliseconds to seconds
            timestamp_seconds = index_price.timestamp // 1000
            
            # Create price record
            price_record = PriceRecord(
                ticker=index_price.ticker,
                price=index_price.price,
                timestamp=timestamp_seconds,
            )
            
            # Store in database
            logger.debug(f"Storing price record for ticker={ticker}")
            saved_record = self.repository.save_price(price_record)
            
            logger.info(
                f"Successfully fetched and stored price for {ticker}: "
                f"${saved_record.price} at timestamp {saved_record.timestamp}"
            )
            
            return saved_record
            
        except DeribitAPIError as e:
            logger.error(f"Failed to fetch price from Deribit API for {ticker}: {e}")
            raise ServiceError(f"Failed to fetch price from API: {e}") from e
        except Exception as e:
            logger.error(f"Failed to fetch and store price for {ticker}: {e}")
            raise ServiceError(f"Failed to fetch and store price: {e}") from e

    def get_all_prices(self, ticker: str) -> List[PriceRecord]:
        """
        Get all historical prices for a ticker.
        
        Args:
            ticker: Currency pair identifier (e.g., "btc_usd", "eth_usd")
            
        Returns:
            List of all PriceRecord objects for the ticker, ordered by timestamp
            
        Raises:
            ServiceError: When query operation fails
        """
        try:
            logger.debug(f"Retrieving all prices for ticker={ticker}")
            records = self.repository.get_all_by_ticker(ticker)
            logger.info(f"Retrieved {len(records)} price records for {ticker}")
            return records
        except Exception as e:
            logger.error(f"Failed to retrieve all prices for {ticker}: {e}")
            raise ServiceError(f"Failed to retrieve prices: {e}") from e

    def get_latest_price(self, ticker: str) -> Optional[PriceRecord]:
        """
        Get the latest price for a ticker.
        
        Args:
            ticker: Currency pair identifier (e.g., "btc_usd", "eth_usd")
            
        Returns:
            Most recent PriceRecord or None if no records exist
            
        Raises:
            ServiceError: When query operation fails
        """
        try:
            logger.debug(f"Retrieving latest price for ticker={ticker}")
            record = self.repository.get_latest_by_ticker(ticker)
            if record:
                logger.info(
                    f"Retrieved latest price for {ticker}: "
                    f"${record.price} at timestamp {record.timestamp}"
                )
            else:
                logger.info(f"No price records found for {ticker}")
            return record
        except Exception as e:
            logger.error(f"Failed to retrieve latest price for {ticker}: {e}")
            raise ServiceError(f"Failed to retrieve latest price: {e}") from e

    def get_prices_by_date_range(
        self,
        ticker: str,
        start_date: Optional[int] = None,
        end_date: Optional[int] = None,
    ) -> List[PriceRecord]:
        """
        Get prices filtered by date range.
        
        Args:
            ticker: Currency pair identifier (e.g., "btc_usd", "eth_usd")
            start_date: Start timestamp (UNIX seconds), inclusive. None means no lower bound
            end_date: End timestamp (UNIX seconds), inclusive. None means no upper bound
            
        Returns:
            List of PriceRecord objects within the date range, ordered by timestamp
            
        Raises:
            ServiceError: When query operation fails
        """
        try:
            logger.debug(
                f"Retrieving prices for ticker={ticker} "
                f"with date range: start={start_date}, end={end_date}"
            )
            records = self.repository.get_by_ticker_and_date_range(
                ticker, start_date, end_date
            )
            logger.info(
                f"Retrieved {len(records)} price records for {ticker} "
                f"within date range"
            )
            return records
        except Exception as e:
            logger.error(
                f"Failed to retrieve prices by date range for {ticker}: {e}"
            )
            raise ServiceError(f"Failed to retrieve prices by date range: {e}") from e
