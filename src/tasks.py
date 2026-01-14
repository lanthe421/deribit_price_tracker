"""Celery tasks for periodic price fetching."""

import asyncio
import logging

from src.celery_app import celery_app
from src.clients.deribit_client import DeribitClient
from src.config import get_settings
from src.database import get_engine, get_session_factory
from src.repositories.price_repository import PriceRepository
from src.services.price_service import PriceService, ServiceError

logger = logging.getLogger(__name__)

# Configured tickers to fetch
CONFIGURED_TICKERS = ["btc_usd", "eth_usd"]


async def fetch_and_store_single_price(ticker: str) -> None:
    """
    Fetch and store price for a single ticker.
    
    This is a helper function that creates the necessary dependencies
    and calls the service layer to fetch and store a price.
    
    Args:
        ticker: Currency pair to fetch (e.g., "btc_usd", "eth_usd")
        
    Raises:
        ServiceError: When fetch or store operation fails
    """
    settings = get_settings()
    
    # Create Deribit client
    deribit_client = DeribitClient(
        base_url=settings.DERIBIT_BASE_URL,
        timeout=settings.DERIBIT_TIMEOUT,
    )
    
    try:
        # Create database session
        engine = get_engine()
        SessionFactory = get_session_factory(engine)
        session = SessionFactory()
        
        try:
            # Create repository and service
            repository = PriceRepository(db_session=session)
            service = PriceService(
                repository=repository,
                deribit_client=deribit_client,
            )
            
            # Fetch and store price
            await service.fetch_and_store_price(ticker)
            
            # Commit transaction
            session.commit()
            
        except Exception as e:
            session.rollback()
            raise
        finally:
            session.close()
            
    finally:
        # Always close the client
        await deribit_client.close()


@celery_app.task(
    name="fetch_crypto_prices",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def fetch_crypto_prices(self) -> dict:
    """
    Celery task to fetch prices for all configured tickers.
    
    This task runs periodically (every 60 seconds) and fetches the current
    index price for each configured cryptocurrency ticker from the Deribit API.
    Prices are stored in the PostgreSQL database.
    
    The task handles errors gracefully - if fetching fails for one ticker,
    it continues with the remaining tickers. Each ticker's success/failure
    is logged and returned in the result.
    
    Returns:
        dict: Dictionary with ticker results and summary
            {
                "success": bool,
                "results": {
                    "btc_usd": {"success": True, "error": None},
                    "eth_usd": {"success": False, "error": "error message"}
                },
                "total": int,
                "successful": int,
                "failed": int
            }
    """
    logger.info(f"Starting periodic price fetch for tickers: {CONFIGURED_TICKERS}")
    
    results = {}
    successful_count = 0
    failed_count = 0
    
    for ticker in CONFIGURED_TICKERS:
        try:
            logger.info(f"Fetching price for {ticker}")
            
            # Run async function in event loop
            asyncio.run(fetch_and_store_single_price(ticker))
            
            results[ticker] = {
                "success": True,
                "error": None,
            }
            successful_count += 1
            logger.info(f"Successfully fetched and stored price for {ticker}")
            
        except ServiceError as e:
            error_msg = str(e)
            results[ticker] = {
                "success": False,
                "error": error_msg,
            }
            failed_count += 1
            logger.error(f"Failed to fetch price for {ticker}: {error_msg}")
            
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            results[ticker] = {
                "success": False,
                "error": error_msg,
            }
            failed_count += 1
            logger.error(f"Unexpected error fetching price for {ticker}: {e}", exc_info=True)
    
    # Prepare summary
    summary = {
        "success": failed_count == 0,
        "results": results,
        "total": len(CONFIGURED_TICKERS),
        "successful": successful_count,
        "failed": failed_count,
    }
    
    logger.info(
        f"Completed periodic price fetch: "
        f"{successful_count}/{len(CONFIGURED_TICKERS)} successful, "
        f"{failed_count} failed"
    )
    
    return summary
