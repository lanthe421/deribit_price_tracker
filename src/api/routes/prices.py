"""API routes for price queries."""

import logging
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from src.clients.deribit_client import DeribitClient
from src.config import get_settings
from src.database import get_session
from src.repositories.price_repository import PriceRepository
from src.services.price_service import PriceService, ServiceError

logger = logging.getLogger(__name__)

router = APIRouter()


# Response models
class PriceRecordResponse(BaseModel):
    """Response model for a single price record."""

    ticker: str = Field(..., description="Currency pair identifier")
    price: str = Field(..., description="Price value as string to preserve precision")
    timestamp: int = Field(..., description="UNIX timestamp in seconds")

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "ticker": "btc_usd",
                "price": "45123.50000000",
                "timestamp": 1704067200,
            }
        }


def get_price_service(request: Request) -> PriceService:
    """
    Dependency to get PriceService instance.
    
    Args:
        request: FastAPI request object
        
    Returns:
        PriceService: Configured service instance
    """
    settings = get_settings()
    
    # Get database session
    session_gen = get_session(request.app.state.db_engine)
    session = next(session_gen)
    
    # Create repository
    repository = PriceRepository(session)
    
    # Create Deribit client
    deribit_client = DeribitClient(
        base_url=settings.DERIBIT_BASE_URL,
        timeout=settings.DERIBIT_TIMEOUT,
    )
    
    # Create and return service
    return PriceService(repository, deribit_client)


def convert_to_response(price_record) -> PriceRecordResponse:
    """
    Convert PriceRecord model to response format.
    
    Args:
        price_record: PriceRecord database model
        
    Returns:
        PriceRecordResponse: API response model
    """
    return PriceRecordResponse(
        ticker=price_record.ticker,
        price=str(price_record.price),
        timestamp=price_record.timestamp,
    )


@router.get(
    "/prices/all",
    response_model=List[PriceRecordResponse],
    summary="Get all price records for a ticker",
    description="Retrieve all historical price records for a specific cryptocurrency ticker",
)
async def get_all_prices(
    request: Request,
    ticker: str = Query(
        ...,
        description="Currency pair identifier (e.g., 'btc_usd', 'eth_usd')",
        example="btc_usd",
    ),
) -> List[PriceRecordResponse]:
    """
    Get all price records for a specific ticker.
    
    Args:
        request: FastAPI request object
        ticker: Currency pair identifier (required)
        
    Returns:
        List of price records
        
    Raises:
        HTTPException: 422 if ticker parameter is invalid
        HTTPException: 500 if service operation fails
    """
    try:
        logger.info(f"GET /api/v1/prices/all - ticker={ticker}")
        
        # Get service instance
        service = get_price_service(request)
        
        # Fetch all prices
        records = service.get_all_prices(ticker)
        
        # Convert to response format
        response = [convert_to_response(record) for record in records]
        
        logger.info(f"Returning {len(response)} price records for {ticker}")
        return response
        
    except ServiceError as e:
        logger.error(f"Service error in get_all_prices: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in get_all_prices: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/prices/latest",
    response_model=PriceRecordResponse,
    summary="Get latest price for a ticker",
    description="Retrieve the most recent price record for a specific cryptocurrency ticker",
)
async def get_latest_price(
    request: Request,
    ticker: str = Query(
        ...,
        description="Currency pair identifier (e.g., 'btc_usd', 'eth_usd')",
        example="btc_usd",
    ),
) -> PriceRecordResponse:
    """
    Get the latest price record for a specific ticker.
    
    Args:
        request: FastAPI request object
        ticker: Currency pair identifier (required)
        
    Returns:
        Latest price record
        
    Raises:
        HTTPException: 404 if no records exist for the ticker
        HTTPException: 422 if ticker parameter is invalid
        HTTPException: 500 if service operation fails
    """
    try:
        logger.info(f"GET /api/v1/prices/latest - ticker={ticker}")
        
        # Get service instance
        service = get_price_service(request)
        
        # Fetch latest price
        record = service.get_latest_price(ticker)
        
        # Return 404 if no records exist
        if record is None:
            logger.info(f"No price records found for {ticker}")
            raise HTTPException(
                status_code=404,
                detail=f"No price records found for ticker '{ticker}'",
            )
        
        # Convert to response format
        response = convert_to_response(record)
        
        logger.info(f"Returning latest price for {ticker}: ${response.price}")
        return response
        
    except HTTPException:
        # Re-raise HTTP exceptions (like 404)
        raise
    except ServiceError as e:
        logger.error(f"Service error in get_latest_price: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in get_latest_price: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/prices/filter",
    response_model=List[PriceRecordResponse],
    summary="Get price records filtered by date range",
    description="Retrieve price records for a ticker within an optional date range",
)
async def get_prices_by_filter(
    request: Request,
    ticker: str = Query(
        ...,
        description="Currency pair identifier (e.g., 'btc_usd', 'eth_usd')",
        example="btc_usd",
    ),
    start_date: Optional[int] = Query(
        None,
        description="Start timestamp (UNIX seconds), inclusive",
        example=1704067200,
        ge=0,
    ),
    end_date: Optional[int] = Query(
        None,
        description="End timestamp (UNIX seconds), inclusive",
        example=1704153600,
        ge=0,
    ),
) -> List[PriceRecordResponse]:
    """
    Get price records filtered by ticker and optional date range.
    
    Args:
        request: FastAPI request object
        ticker: Currency pair identifier (required)
        start_date: Start timestamp in UNIX seconds (optional)
        end_date: End timestamp in UNIX seconds (optional)
        
    Returns:
        List of price records within the date range
        
    Raises:
        HTTPException: 422 if parameters are invalid
        HTTPException: 500 if service operation fails
    """
    try:
        logger.info(
            f"GET /api/v1/prices/filter - ticker={ticker}, "
            f"start_date={start_date}, end_date={end_date}"
        )
        
        # Validate date range if both provided
        if start_date is not None and end_date is not None:
            if start_date > end_date:
                raise HTTPException(
                    status_code=422,
                    detail="start_date must be less than or equal to end_date",
                )
        
        # Get service instance
        service = get_price_service(request)
        
        # Fetch filtered prices
        records = service.get_prices_by_date_range(ticker, start_date, end_date)
        
        # Convert to response format
        response = [convert_to_response(record) for record in records]
        
        logger.info(
            f"Returning {len(response)} filtered price records for {ticker}"
        )
        return response
        
    except HTTPException:
        # Re-raise HTTP exceptions (like 422)
        raise
    except ServiceError as e:
        logger.error(f"Service error in get_prices_by_filter: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error in get_prices_by_filter: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
