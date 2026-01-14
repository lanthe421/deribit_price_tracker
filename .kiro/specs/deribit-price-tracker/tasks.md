# Implementation Plan: Deribit Price Tracker

## Overview

This implementation plan breaks down the Deribit Price Tracker system into discrete, incremental coding tasks. Each task builds on previous work, with testing integrated throughout to validate functionality early. The implementation follows clean architecture principles with clear separation of concerns.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create Python project with Poetry or pip requirements
  - Configure project structure: `src/`, `tests/`, `docker/`
  - Install core dependencies: FastAPI, SQLAlchemy, Celery, aiohttp, Pydantic, Hypothesis
  - Set up development dependencies: pytest, mypy, black, flake8
  - Create `.env.example` file with required environment variables
  - _Requirements: 12.1, 12.5, 12.6_

    - [x] 2. Implement configuration management
  - Create `src/config.py` with Pydantic Settings class
  - Define environment variables: DATABASE_URL, CELERY_BROKER_URL, DERIBIT_BASE_URL, LOG_LEVEL
  - Add validation for required configuration values
  - _Requirements: 12.1_

- [x] 3. Set up database models and schema
  - [x] 3.1 Create SQLAlchemy database models
    - Define `PriceRecord` model with columns: id, ticker, price, timestamp, created_at
    - Add indexes on ticker, timestamp, and (ticker, timestamp)
    - Configure Decimal type for price field
    - _Requirements: 3.1, 3.2, 3.3, 8.3, 8.4_

  - [ ]* 3.2 Write property test for price record model
    - **Property 2: Fetched Prices Store Complete Data**
    - **Validates: Requirements 3.1, 3.2, 3.3**

  - [x] 3.3 Create database initialization script
    - Implement `src/database.py` with engine and session factory
    - Add `create_tables()` function for schema creation
    - Add database connection health check
    - _Requirements: 8.2_

- [x] 4. Implement Deribit API client
  - [x] 4.1 Create async Deribit client class
    - Implement `src/clients/deribit_client.py`
    - Add `__init__` method with aiohttp ClientSession initialization
    - Implement `get_index_price(ticker: str)` async method
    - Add proper error handling for HTTP errors and timeouts
    - Implement `close()` method for connection cleanup
    - _Requirements: 1.1, 1.2, 1.3, 7.1, 7.3_

  - [ ]* 4.2 Write property test for API error handling
    - **Property 12: API Errors Are Handled Gracefully**
    - **Validates: Requirements 1.4, 1.5**

  - [ ]* 4.3 Write property test for connection cleanup
    - **Property 13: HTTP Connections Are Properly Closed**
    - **Validates: Requirements 7.4**

  - [ ]* 4.4 Write unit tests for Deribit client
    - Test successful price fetch with mocked response
    - Test HTTP timeout handling
    - Test invalid response format handling
    - _Requirements: 10.2_

- [x] 5. Implement repository layer
  - [x] 5.1 Create price repository class
    - Implement `src/repositories/price_repository.py`
    - Add `save_price(price_record: PriceRecord)` method
    - Add `get_all_by_ticker(ticker: str)` method
    - Add `get_latest_by_ticker(ticker: str)` method
    - Add `get_by_ticker_and_date_range(ticker, start_date, end_date)` method
    - Include proper error handling and logging
    - _Requirements: 3.5, 12.1_

  - [ ]* 5.2 Write property test for database error handling
    - **Property 11: Database Errors Are Handled Without Crash**
    - **Validates: Requirements 3.5, 3.6**

  - [ ]* 5.3 Write unit tests for repository methods
    - Test save operation with valid data
    - Test query methods with various database states
    - Test empty result scenarios
    - _Requirements: 10.3_

- [x] 6. Implement service layer
  - [x] 6.1 Create price service class
    - Implement `src/services/price_service.py`
    - Add `fetch_and_store_price(ticker: str)` async method
    - Add `get_all_prices(ticker: str)` method
    - Add `get_latest_price(ticker: str)` method
    - Add `get_prices_by_date_range(ticker, start_date, end_date)` method
    - Coordinate between Deribit client and repository
    - _Requirements: 12.1_

  - [ ]* 6.2 Write property test for complete data storage
    - **Property 1: All Configured Tickers Are Fetched**
    - **Validates: Requirements 1.1, 1.2, 2.3**

  - [ ]* 6.3 Write unit tests for service layer
    - Test fetch and store workflow with mocks
    - Test error propagation from client and repository
    - _Requirements: 10.1_

- [x] 7. Checkpoint - Ensure core data flow works
  - Run all tests to verify data fetching and storage
  - Manually test database operations
  - Ensure all tests pass, ask the user if questions arise

- [x] 8. Implement Celery tasks
  - [x] 8.1 Set up Celery application
    - Create `src/celery_app.py` with Celery configuration
    - Configure Redis broker and result backend
    - Set up task serialization and retry policies
    - _Requirements: 2.2_

  - [x] 8.2 Implement periodic price fetching task
    - Create `@celery_app.task` for `fetch_crypto_prices()`
    - Iterate through configured tickers (btc_usd, eth_usd)
    - Call service layer to fetch and store prices
    - Add error handling and logging for each ticker
    - _Requirements: 1.1, 1.2, 2.1, 2.3_

  - [x] 8.3 Configure Celery Beat schedule
    - Add beat schedule for 60-second intervals
    - Configure task to prevent concurrent execution
    - _Requirements: 2.1, 2.4_

  - [ ]* 8.4 Write integration test for periodic execution
    - **Property 10: Periodic Task Executes Every Minute**
    - **Validates: Requirements 2.1**

- [x] 9. Implement FastAPI endpoints
  - [x] 9.1 Create FastAPI application setup
    - Implement `src/main.py` with FastAPI app initialization
    - Configure CORS, logging, and middleware
    - Add startup and shutdown event handlers
    - _Requirements: 12.1_

  - [x] 9.2 Implement GET /api/v1/prices/all endpoint
    - Create `src/api/routes/prices.py`
    - Add endpoint with required `ticker` query parameter
    - Validate ticker parameter with Pydantic
    - Call service layer to fetch all prices
    - Return JSON response with price records
    - _Requirements: 4.1, 4.2, 4.3_

  - [ ]* 9.3 Write property test for ticker query filtering
    - **Property 3: Ticker Query Returns Only Matching Records**
    - **Validates: Requirements 4.3**

  - [ ]* 9.4 Write property test for missing ticker parameter
    - **Property 6: Missing Ticker Parameter Returns 422**
    - **Validates: Requirements 4.2, 4.4, 5.2, 5.4, 6.2**

  - [x] 9.5 Implement GET /api/v1/prices/latest endpoint
    - Add endpoint with required `ticker` query parameter
    - Call service layer to fetch latest price
    - Return 404 if no records exist
    - Return JSON response with single price record
    - _Requirements: 5.1, 5.2, 5.3_

  - [ ]* 9.6 Write property test for latest price selection
    - **Property 4: Latest Price Has Maximum Timestamp**
    - **Validates: Requirements 5.3**

  - [x] 9.7 Implement GET /api/v1/prices/filter endpoint
    - Add endpoint with required `ticker` and optional `start_date`, `end_date` parameters
    - Validate date parameters (UNIX timestamps)
    - Call service layer with date range filter
    - Return JSON response with filtered price records
    - _Requirements: 6.1, 6.2, 6.4, 6.5, 6.6_

  - [ ]* 9.8 Write property test for date range filtering
    - **Property 5: Date Filter Respects Range Boundaries**
    - **Validates: Requirements 6.4, 6.5, 6.6**

  - [ ]* 9.9 Write property test for invalid date format
    - **Property 7: Invalid Date Format Returns 422**
    - **Validates: Requirements 6.7**

  - [ ]* 9.10 Write property test for empty results
    - **Property 8: Empty Results Return Appropriate Status**
    - **Validates: Requirements 4.5, 5.5, 6.8**

  - [ ]* 9.11 Write property test for response format
    - **Property 9: Response Records Contain Required Fields**
    - **Validates: Requirements 4.6, 5.6**

  - [ ]* 9.12 Write unit tests for API endpoints
    - Test each endpoint with valid parameters
    - Test validation errors (missing/invalid parameters)
    - Test empty result scenarios
    - _Requirements: 10.1_

- [x] 10. Checkpoint - Ensure API works end-to-end
  - Run all tests to verify API functionality
  - Manually test each endpoint with curl or Postman
  - Ensure all tests pass, ask the user if questions arise

- [x] 11. Set up Docker containers
  - [x] 11.1 Create Dockerfile for application
    - Create `Dockerfile` with Python base image
    - Install dependencies and copy source code
    - Configure entrypoint for FastAPI and Celery
    - _Requirements: 9.1_

  - [x] 11.2 Create Docker Compose configuration
    - Create `docker-compose.yml` with services: app, db, redis, celery, celery-beat
    - Configure PostgreSQL container with volume
    - Configure Redis container
    - Set up networking between containers
    - Add health checks and depends_on configuration
    - _Requirements: 9.2, 9.3, 9.4, 9.5_

  - [x] 11.3 Create environment configuration
    - Create `.env` file for Docker environment variables
    - Configure database connection string
    - Configure Celery broker URL
    - _Requirements: 11.3_

  - [ ]* 11.4 Test Docker deployment
    - Build and start containers with docker-compose
    - Verify database initialization
    - Verify API accessibility
    - Verify Celery task execution
    - _Requirements: 9.4_

- [x] 12. Create documentation
  - [x] 12.1 Write README.md
    - Add project overview and features
    - Add prerequisites (Docker, Docker Compose)
    - Add installation instructions
    - Add configuration guide (environment variables)
    - Add usage instructions (starting containers, accessing API)
    - Add API endpoint documentation with examples
    - Add testing instructions
    - _Requirements: 11.1, 11.2, 11.3, 11.5, 11.6_

  - [x] 12.2 Add Design Decisions section to README
    - Explain why FastAPI was chosen
    - Explain why Celery was chosen for scheduling
    - Explain why PostgreSQL was chosen
    - Explain why aiohttp was chosen
    - Explain clean architecture approach
    - Explain why Decimal is used for prices
    - Explain Docker Compose setup
    - Explain no global variables approach
    - Explain type hints usage
    - Explain Pydantic for configuration
    - _Requirements: 11.4_

  - [ ]* 12.3 Create API documentation
    - Add OpenAPI/Swagger documentation (auto-generated by FastAPI)
    - Add example requests and responses for each endpoint
    - _Requirements: 11.6_

- [-] 13. Final integration and testing
  - [x] 13.1 Run complete test suite
    - Execute all unit tests
    - Execute all property-based tests
    - Verify test coverage
    - _Requirements: 10.5_

  - [ ] 13.2 Perform end-to-end testing
    - Start all containers
    - Wait for Celery to fetch prices
    - Query API endpoints to verify data
    - Test error scenarios
    - _Requirements: 10.5_

  - [ ] 13.3 Code quality checks
    - Run mypy for type checking
    - Run black for code formatting
    - Run flake8 for linting
    - Verify no global variables (except config)
    - _Requirements: 12.2, 12.4, 12.5, 12.6_

- [ ] 14. Final checkpoint - Complete system verification
  - Ensure all tests pass
  - Ensure Docker deployment works
  - Ensure documentation is complete
  - Ask the user if questions arise

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at key milestones
- Property tests validate universal correctness properties across many inputs
- Unit tests validate specific examples and edge cases
- The implementation follows clean architecture with Repository → Service → API layers
- All code should include type hints and follow PEP 8 style guidelines
