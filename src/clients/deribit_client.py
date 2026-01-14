"""Asynchronous client for Deribit API."""

import asyncio
import logging
from decimal import Decimal
from typing import Optional

import aiohttp
from pydantic import BaseModel, Field


logger = logging.getLogger(__name__)


class IndexPrice(BaseModel):
    """Data model for index price response."""

    ticker: str = Field(..., description="Currency pair identifier")
    price: Decimal = Field(..., description="Index price value")
    timestamp: int = Field(..., description="UNIX timestamp in milliseconds")


class DeribitAPIError(Exception):
    """Exception raised when Deribit API request fails."""

    pass


class DeribitClient:
    """
    Asynchronous client for fetching cryptocurrency prices from Deribit API.
    
    This client uses aiohttp for non-blocking HTTP requests and maintains
    a connection pool for efficient resource usage.
    
    Attributes:
        base_url: Base URL for Deribit API
        timeout: Request timeout in seconds
        session: aiohttp ClientSession for HTTP requests
    """

    def __init__(self, base_url: str, timeout: int = 10):
        """
        Initialize Deribit client.
        
        Args:
            base_url: Base URL for Deribit API (e.g., "https://www.deribit.com/api/v2")
            timeout: Timeout in seconds for HTTP requests (default: 10)
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self._session: Optional[aiohttp.ClientSession] = None
        logger.info(f"Initialized DeribitClient with base_url={base_url}, timeout={timeout}s")

    @property
    def session(self) -> aiohttp.ClientSession:
        """
        Get or create aiohttp ClientSession.
        
        Returns:
            aiohttp.ClientSession: Active HTTP session
        """
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(timeout=self.timeout)
            logger.debug("Created new aiohttp ClientSession")
        return self._session

    async def get_index_price(self, ticker: str) -> IndexPrice:
        """
        Fetch index price for a specific ticker from Deribit API.
        
        Args:
            ticker: Currency pair (e.g., "btc_usd", "eth_usd")
            
        Returns:
            IndexPrice: Object containing ticker, price, and timestamp
            
        Raises:
            DeribitAPIError: When API request fails or returns invalid data
            ValueError: When ticker format is invalid
        """
        if not ticker or not ticker.strip():
            raise ValueError("Ticker cannot be empty")
        
        # Convert ticker to Deribit format (btc_usd -> btc_usd)
        ticker_lower = ticker.lower().strip()
        
        # Construct API endpoint
        endpoint = f"{self.base_url}/public/get_index_price"
        params = {"index_name": ticker_lower}
        
        logger.debug(f"Fetching index price for ticker={ticker_lower}")
        
        try:
            async with self.session.get(endpoint, params=params) as response:
                # Check HTTP status
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(
                        f"Deribit API returned status {response.status}: {error_text}"
                    )
                    raise DeribitAPIError(
                        f"HTTP {response.status}: {error_text}"
                    )
                
                # Parse JSON response
                data = await response.json()
                
                # Validate response structure
                if "result" not in data:
                    logger.error(f"Invalid response structure: {data}")
                    raise DeribitAPIError(
                        f"Invalid response structure: missing 'result' field"
                    )
                
                result = data["result"]
                
                # Extract price and timestamp
                if "index_price" not in result:
                    logger.error(f"Missing 'index_price' in result: {result}")
                    raise DeribitAPIError(
                        f"Invalid response: missing 'index_price' field"
                    )
                
                # Deribit returns timestamp in microseconds at the top level (usIn field)
                # Convert from microseconds to milliseconds
                timestamp_us = data.get("usIn", 0)
                timestamp_ms = timestamp_us // 1000 if timestamp_us else 0
                
                # Create IndexPrice object
                index_price = IndexPrice(
                    ticker=ticker_lower,
                    price=Decimal(str(result["index_price"])),
                    timestamp=timestamp_ms,
                )
                
                logger.info(
                    f"Successfully fetched price for {ticker_lower}: "
                    f"${index_price.price} at timestamp {timestamp_ms}"
                )
                
                return index_price
                
        except aiohttp.ClientError as e:
            logger.error(f"HTTP client error while fetching {ticker_lower}: {e}")
            raise DeribitAPIError(f"HTTP client error: {e}") from e
        except asyncio.TimeoutError as e:
            logger.error(f"Timeout while fetching {ticker_lower}: {e}")
            raise DeribitAPIError(f"Request timeout: {e}") from e
        except (KeyError, ValueError, TypeError) as e:
            logger.error(f"Error parsing response for {ticker_lower}: {e}")
            raise DeribitAPIError(f"Invalid response format: {e}") from e

    async def close(self):
        """
        Close HTTP session and cleanup resources.
        
        This method should be called when the client is no longer needed
        to properly release connection resources.
        """
        if self._session and not self._session.closed:
            await self._session.close()
            logger.info("Closed DeribitClient HTTP session")
