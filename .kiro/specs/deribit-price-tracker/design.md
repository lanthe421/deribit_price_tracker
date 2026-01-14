# Design Document: Deribit Price Tracker

## Overview

The Deribit Price Tracker is a Python-based system that periodically fetches cryptocurrency index prices from the Deribit exchange and provides a REST API for querying historical price data. The system follows clean architecture principles with clear separation between data access, business logic, and API layers.

The system consists of three main components:
1. **Deribit Client** - Asynchronous HTTP client for fetching index prices
2. **Periodic Task Scheduler** - Celery-based scheduler for automated price collection
3. **REST API** - FastAPI application for querying stored price data

## Architecture

### High-Level Architecture

```
┌─────────────────┐
│   FastAPI       │
│   REST API      │◄──── HTTP Requests
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Service       │
│   Layer         │
└────────┬────────┘
         │
         ▼
┌─────────────────┐      ┌──────────────┐
│   Repository    │◄────►│  PostgreSQL  │
│   Layer         │      │   Database   │
└─────────────────┘      └──────────────┘
         ▲
         │
┌────────┴────────┐
│  Celery Task    │
│  Scheduler      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Deribit API    │◄──── aiohttp
│  Client         │
└─────────────────┘
```

### Technology Stack

- **Python 3.11+**: Primary programming language
- **FastAPI**: Web framework for REST API
- **Celery**: Distributed task queue for periodic execution
- **Redis**: Message broker for Celery
- **PostgreSQL**: Relational database for price storage
- **SQLAlchemy**: ORM for database operations
- **aiohttp**: Asynchronous HTTP client library
- **Pydantic**: Data validation and settings management
- **Docker & Docker Compose**: Containerization and orchestration

## Components and Interfaces

### 1. Deribit API Client

**Purpose**: Fetch cryptocurrency index prices from Deribit exchange using asynchronous HTTP requests.

**Interface**:
```python
class DeribitClient:
    """Asynchronous client for Deribit API."""
    
    def __init__(self, base_url: str, timeout: int = 10):
        """Initialize client with base URL and timeout."""
        pass
    
    async def get_index_price(self, ticker: str) -> IndexPrice:
        """
        Fetch index price for a specific ticker.
        
        Args:
            ticker: Currency pair (e.g., "btc_usd", "eth_usd")
            
        Returns:
            IndexPrice object containing ticker, price, and timestamp
            
        Raises:
            DeribitAPIError: When API request fails
            ValidationError: When response data is invalid
        """
        pass
    
    async def close(self):
        """Close HTTP session and cleanup resources."""
        pass
```

**Implementation Details**:
- Uses aiohttp.ClientSession for connection pooling
- Base URL: `https://www.deribit.com/api/v2`
- Endpoint: `/public/get_index_price?index_name={currency}_usd`
- Converts currency ticker to Deribit format (btc_usd → btc_usd)
- Handles HTTP errors and timeouts gracefully
- Logs all API interactions for debugging

### 2. Data Models

**Purpose**: Define data structures for price records and API responses.

**Price Record Model**:
```python
class PriceRecord(BaseModel):
    """Price record data model."""
    id: Optional[int] = None
    ticker: str
    price: Decimal
    timestamp: int  # UNIX timestamp in seconds
    created_at: Optional[datetime] = None
```

**Database Schema**:
```sql
CREATE TABLE price_records (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL,
    price NUMERIC(20, 8) NOT NULL,
    timestamp BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_ticker (ticker),
    INDEX idx_timestamp (timestamp),
    INDEX idx_ticker_timestamp (ticker, timestamp)
);
```

### 3. Repository Layer

**Purpose**: Abstract database operations and provide clean interface for data access.

**Interface**:
```python
class PriceRepository:
    """Repository for price record database operations."""
    
    def __init__(self, db_session: Session):
        """Initialize repository with database session."""
        pass
    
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
        pass
    
    def get_all_by_ticker(self, ticker: str) -> List[PriceRecord]:
        """Get all price records for a ticker."""
        pass
    
    def get_latest_by_ticker(self, ticker: str) -> Optional[PriceRecord]:
        """Get the most recent price record for a ticker."""
        pass
    
    def get_by_ticker_and_date_range(
        self,
        ticker: str,
        start_date: Optional[int] = None,
        end_date: Optional[int] = None
    ) -> List[PriceRecord]:
        """Get price records filtered by ticker and date range."""
        pass
```

### 4. Service Layer

**Purpose**: Implement business logic and coordinate between repository and API layers.

**Interface**:
```python
class PriceService:
    """Service layer for price operations."""
    
    def __init__(self, repository: PriceRepository, deribit_client: DeribitClient):
        """Initialize service with repository and API client."""
        pass
    
    async def fetch_and_store_price(self, ticker: str) -> PriceRecord:
        """
        Fetch price from Deribit and store in database.
        
        Args:
            ticker: Currency pair to fetch
            
        Returns:
            Stored PriceRecord
            
        Raises:
            ServiceError: When fetch or store operation fails
        """
        pass
    
    def get_all_prices(self, ticker: str) -> List[PriceRecord]:
        """Get all historical prices for a ticker."""
        pass
    
    def get_latest_price(self, ticker: str) -> Optional[PriceRecord]:
        """Get the latest price for a ticker."""
        pass
    
    def get_prices_by_date_range(
        self,
        ticker: str,
        start_date: Optional[int],
        end_date: Optional[int]
    ) -> List[PriceRecord]:
        """Get prices filtered by date range."""
        pass
```

### 5. Celery Tasks

**Purpose**: Schedule periodic price fetching operations.

**Task Definition**:
```python
@celery_app.task(name="fetch_crypto_prices")
def fetch_crypto_prices():
    """
    Celery task to fetch prices for all configured tickers.
    Runs every 60 seconds.
    """
    tickers = ["btc_usd", "eth_usd"]
    
    for ticker in tickers:
        try:
            # Fetch and store price
            asyncio.run(fetch_and_store_single_price(ticker))
        except Exception as e:
            logger.error(f"Failed to fetch price for {ticker}: {e}")
```

**Celery Configuration**:
- Broker: Redis
- Result backend: Redis
- Task serializer: JSON
- Beat schedule: Every 60 seconds
- Task retry policy: 3 retries with exponential backoff

### 6. FastAPI REST API

**Purpose**: Provide HTTP endpoints for querying price data.

**Endpoints**:

**GET /api/v1/prices/all**
- Query Parameters:
  - `ticker` (required): Currency pair (btc_usd, eth_usd)
- Response: List of all price records
- Status Codes: 200 (success), 422 (validation error)

**GET /api/v1/prices/latest**
- Query Parameters:
  - `ticker` (required): Currency pair
- Response: Single latest price record
- Status Codes: 200 (success), 404 (not found), 422 (validation error)

**GET /api/v1/prices/filter**
- Query Parameters:
  - `ticker` (required): Currency pair
  - `start_date` (optional): Start timestamp (UNIX seconds)
  - `end_date` (optional): End timestamp (UNIX seconds)
- Response: List of filtered price records
- Status Codes: 200 (success), 422 (validation error)

**API Response Format**:
```json
{
  "ticker": "btc_usd",
  "price": "45123.50",
  "timestamp": 1704067200
}
```

## Data Models

### PriceRecord

**Fields**:
- `id`: Auto-incrementing primary key
- `ticker`: String identifier for currency pair (max 20 chars)
- `price`: Decimal with 8 decimal places for precision
- `timestamp`: UNIX timestamp in seconds (integer)
- `created_at`: Database insertion timestamp

**Validation Rules**:
- Ticker must be non-empty and lowercase
- Price must be positive
- Timestamp must be valid UNIX timestamp

### Configuration

**Environment Variables**:
```python
class Settings(BaseSettings):
    # Database
    DATABASE_URL: str
    
    # Deribit API
    DERIBIT_BASE_URL: str = "https://www.deribit.com/api/v2"
    DERIBIT_TIMEOUT: int = 10
    
    # Celery
    CELERY_BROKER_URL: str
    CELERY_RESULT_BACKEND: str
    
    # Application
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: All Configured Tickers Are Fetched

*For any* execution of the Price_Tracker task, the system should fetch index prices for all configured tickers (btc_usd and eth_usd).

**Validates: Requirements 1.1, 1.2, 2.3**

### Property 2: Fetched Prices Store Complete Data

*For any* successful price fetch from Deribit API, the stored price record should contain the ticker symbol, a positive price value, and a valid UNIX timestamp.

**Validates: Requirements 3.1, 3.2, 3.3**

### Property 3: Ticker Query Returns Only Matching Records

*For any* ticker query to any API endpoint, all returned price records should have a ticker field that exactly matches the requested ticker parameter.

**Validates: Requirements 4.3**

### Property 4: Latest Price Has Maximum Timestamp

*For any* ticker with stored price records, the latest price endpoint should return the record with the maximum timestamp value for that ticker.

**Validates: Requirements 5.3**

### Property 5: Date Filter Respects Range Boundaries

*For any* date range query with start_date and/or end_date parameters, all returned records should have timestamps within the specified boundaries (>= start_date if provided, <= end_date if provided).

**Validates: Requirements 6.4, 6.5, 6.6**

### Property 6: Missing Ticker Parameter Returns 422

*For any* API endpoint request missing the required "ticker" query parameter, the API should return HTTP 422 validation error with a descriptive message.

**Validates: Requirements 4.2, 4.4, 5.2, 5.4, 6.2**

### Property 7: Invalid Date Format Returns 422

*For any* date filter request with invalid date format, the API should return HTTP 422 validation error.

**Validates: Requirements 6.7**

### Property 8: Empty Results Return Appropriate Status

*For any* valid ticker query that matches no records, the API should return an empty list with HTTP 200 status for list endpoints, or HTTP 404 status for single-record endpoints.

**Validates: Requirements 4.5, 5.5, 6.8**

### Property 9: Response Records Contain Required Fields

*For any* API response containing price records, each record should include ticker, price, and timestamp fields.

**Validates: Requirements 4.6, 5.6**

### Property 10: Periodic Task Executes Every Minute

*For any* 5-minute observation window, the Celery task should execute approximately 5 times (once per minute), with execution times spaced roughly 60 seconds apart.

**Validates: Requirements 2.1**

### Property 11: Database Errors Are Handled Without Crash

*For any* database operation that fails due to connection error, the system should log the error, attempt retry according to retry policy, and not crash the application.

**Validates: Requirements 3.5, 3.6**

### Property 12: API Errors Are Handled Gracefully

*For any* Deribit API request that fails (timeout, HTTP error, invalid response), the client should log the error and continue operation without crashing the scheduler.

**Validates: Requirements 1.4, 1.5**

### Property 13: HTTP Connections Are Properly Closed

*For any* sequence of API requests, when the application shuts down, all aiohttp connections should be properly closed without resource leaks.

**Validates: Requirements 7.4**

## Error Handling

### Error Categories

**1. External API Errors**:
- HTTP timeouts: Retry with exponential backoff (max 3 attempts)
- HTTP 4xx errors: Log and skip (invalid request)
- HTTP 5xx errors: Retry with exponential backoff
- Network errors: Retry with exponential backoff
- Invalid response format: Log and skip

**2. Database Errors**:
- Connection errors: Retry with exponential backoff (max 3 attempts)
- Constraint violations: Log and skip
- Transaction errors: Rollback and retry

**3. Validation Errors**:
- Invalid ticker format: Return HTTP 422 with error details
- Invalid date format: Return HTTP 422 with error details
- Missing required parameters: Return HTTP 422 with error details

**4. Application Errors**:
- Configuration errors: Fail fast on startup
- Unexpected exceptions: Log with full traceback, return HTTP 500

### Logging Strategy

- **DEBUG**: Detailed request/response data
- **INFO**: Successful operations, task executions
- **WARNING**: Retryable errors, degraded performance
- **ERROR**: Failed operations after retries
- **CRITICAL**: System-level failures

## Testing Strategy

### Unit Tests

**API Endpoints**:
- Test each endpoint with valid parameters
- Test missing required parameters (422 response)
- Test invalid parameter formats (422 response)
- Test empty result scenarios
- Test database connection errors

**Deribit Client**:
- Test successful price fetch
- Test HTTP timeout handling
- Test invalid response handling
- Test connection cleanup

**Repository Layer**:
- Test save operation
- Test query operations (all, latest, filtered)
- Test empty result handling
- Test database constraint violations

**Service Layer**:
- Test fetch and store workflow
- Test error propagation
- Test business logic validation

### Property-Based Tests

Each correctness property will be implemented as a property-based test using the **Hypothesis** library for Python. Each test will run a minimum of 100 iterations with randomly generated inputs.

**Test Configuration**:
```python
from hypothesis import given, settings
import hypothesis.strategies as st

@settings(max_examples=100)
@given(ticker=st.sampled_from(["btc_usd", "eth_usd"]))
def test_property_ticker_query_returns_matching_records(ticker):
    """Feature: deribit-price-tracker, Property 2: Ticker Query Returns Only Matching Records"""
    # Test implementation
    pass
```

**Property Test Coverage**:
- Property 1: Test with random valid price data
- Property 2: Test with random tickers and database states
- Property 3: Test with random sets of price records
- Property 4: Test with random date ranges
- Property 5: Test with random non-existent tickers
- Property 6: Test with random missing parameters
- Property 7: Test with time-based observations (integration test)
- Property 8: Test with simulated database failures
- Property 9: Test with simulated API failures
- Property 10: Test with multiple request sequences

### Integration Tests

- Test full workflow: Celery task → Deribit API → Database → API query
- Test Docker container startup and connectivity
- Test database migrations
- Test API authentication (if implemented)

### Test Database

- Use separate test database or in-memory SQLite for unit tests
- Use Docker PostgreSQL container for integration tests
- Reset database state between tests

## Design Decisions

### 1. Why FastAPI?

FastAPI provides automatic API documentation (OpenAPI/Swagger), built-in request validation with Pydantic, and excellent async support. It's modern, fast, and has great developer experience.

### 2. Why Celery for Scheduling?

Celery is a mature, production-ready distributed task queue with excellent support for periodic tasks via Celery Beat. It provides reliability, monitoring, and scalability out of the box.

### 3. Why PostgreSQL?

PostgreSQL offers robust ACID guarantees, excellent performance for time-series data, and rich indexing capabilities. It's a reliable choice for financial data storage.

### 4. Why aiohttp?

aiohttp provides true asynchronous HTTP requests, which is essential for non-blocking I/O operations. This allows the system to handle multiple concurrent requests efficiently without thread overhead.

### 5. Why Separate Layers (Repository, Service, API)?

Clean architecture with separated concerns makes the code:
- **Testable**: Each layer can be tested independently with mocks
- **Maintainable**: Changes to one layer don't cascade to others
- **Extensible**: New features can be added without modifying existing code
- **Understandable**: Clear responsibilities for each component

### 6. Why Decimal for Price Storage?

Floating-point arithmetic has precision issues that are unacceptable for financial data. Decimal provides exact decimal representation, preventing rounding errors.

### 7. Why Docker Compose?

Docker Compose simplifies multi-container orchestration, making it easy to run the application, database, and Redis broker together. It ensures consistent environments across development and production.

### 8. Why No Global Variables?

Global variables create hidden dependencies, make testing difficult, and can cause race conditions in concurrent environments. Dependency injection through constructors makes dependencies explicit and testable.

### 9. Why Type Hints?

Type hints improve code readability, enable static type checking with mypy, and provide better IDE support. They serve as inline documentation and catch type-related bugs early.

### 10. Why Pydantic for Configuration?

Pydantic provides automatic validation of environment variables, type conversion, and clear error messages. It ensures configuration errors are caught at startup rather than runtime.
