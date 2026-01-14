# Requirements Document

## Introduction

This document specifies the requirements for a cryptocurrency price tracking system that integrates with the Deribit exchange API. The system periodically fetches BTC_USD and ETH_USD index prices, stores them in a PostgreSQL database, and provides a REST API for querying historical price data.

## Glossary

- **Deribit_Client**: The component responsible for fetching cryptocurrency prices from the Deribit exchange API
- **Price_Tracker**: The periodic task scheduler that triggers price fetching every minute
- **Database**: PostgreSQL database storing cryptocurrency price records
- **API_Server**: FastAPI application providing REST endpoints for price data queries
- **Price_Record**: A data entry containing ticker symbol, price value, and UNIX timestamp
- **Ticker**: Cryptocurrency pair identifier (e.g., "btc_usd", "eth_usd")
- **Index_Price**: The current market price of a cryptocurrency on Deribit exchange
- **UNIX_Timestamp**: Time representation as seconds since January 1, 1970 UTC

## Requirements

### Requirement 1: Fetch Cryptocurrency Prices

**User Story:** As a system, I want to fetch current cryptocurrency prices from Deribit exchange, so that I can track market data over time.

#### Acceptance Criteria

1. WHEN the Price_Tracker executes THEN the Deribit_Client SHALL fetch the index price for btc_usd
2. WHEN the Price_Tracker executes THEN the Deribit_Client SHALL fetch the index price for eth_usd
3. WHEN fetching prices THEN the Deribit_Client SHALL use the Deribit public API endpoint for index prices
4. WHEN the API request fails THEN the Deribit_Client SHALL log the error and continue operation
5. WHEN the API returns invalid data THEN the Deribit_Client SHALL handle the error gracefully

### Requirement 2: Periodic Price Collection

**User Story:** As a system administrator, I want prices to be collected automatically every minute, so that I maintain continuous market data without manual intervention.

#### Acceptance Criteria

1. THE Price_Tracker SHALL execute the price fetching task every 60 seconds
2. WHEN the Price_Tracker starts THEN the system SHALL use Celery for task scheduling
3. WHEN a scheduled task executes THEN the Price_Tracker SHALL trigger price fetching for all configured tickers
4. WHEN a task is running THEN the Price_Tracker SHALL not start another instance of the same task
5. WHEN the system restarts THEN the Price_Tracker SHALL resume periodic execution automatically

### Requirement 3: Store Price Data

**User Story:** As a system, I want to persist fetched price data in a database, so that historical data is available for analysis and queries.

#### Acceptance Criteria

1. WHEN a price is fetched successfully THEN the Database SHALL store the ticker symbol
2. WHEN a price is fetched successfully THEN the Database SHALL store the price value
3. WHEN a price is fetched successfully THEN the Database SHALL store the current time as UNIX timestamp
4. THE Database SHALL use PostgreSQL as the storage engine
5. WHEN storing a price record THEN the Database SHALL ensure data integrity and handle connection errors
6. WHEN a database write fails THEN the system SHALL log the error and retry the operation

### Requirement 4: Query All Price Records by Ticker

**User Story:** As a developer, I want to retrieve all historical price records for a specific cryptocurrency, so that I can analyze price trends over time.

#### Acceptance Criteria

1. THE API_Server SHALL provide a GET endpoint for retrieving all price records
2. WHEN the endpoint is called THEN the API_Server SHALL require a "ticker" query parameter
3. WHEN a valid ticker is provided THEN the API_Server SHALL return all Price_Record entries for that ticker
4. WHEN the ticker parameter is missing THEN the API_Server SHALL return an HTTP 422 validation error
5. WHEN no records exist for the ticker THEN the API_Server SHALL return an empty list with HTTP 200 status
6. WHEN records are returned THEN the API_Server SHALL include ticker, price, and timestamp for each record

### Requirement 5: Query Latest Price by Ticker

**User Story:** As a developer, I want to retrieve the most recent price for a specific cryptocurrency, so that I can display current market data.

#### Acceptance Criteria

1. THE API_Server SHALL provide a GET endpoint for retrieving the latest price
2. WHEN the endpoint is called THEN the API_Server SHALL require a "ticker" query parameter
3. WHEN a valid ticker is provided THEN the API_Server SHALL return the most recent Price_Record for that ticker
4. WHEN the ticker parameter is missing THEN the API_Server SHALL return an HTTP 422 validation error
5. WHEN no records exist for the ticker THEN the API_Server SHALL return an HTTP 404 error
6. WHEN the latest record is returned THEN the API_Server SHALL include ticker, price, and timestamp

### Requirement 6: Query Price Records by Date Filter

**User Story:** As a developer, I want to retrieve price records within a specific date range, so that I can analyze historical price movements for a given period.

#### Acceptance Criteria

1. THE API_Server SHALL provide a GET endpoint for retrieving price records with date filtering
2. WHEN the endpoint is called THEN the API_Server SHALL require a "ticker" query parameter
3. WHEN the endpoint is called THEN the API_Server SHALL accept optional "start_date" and "end_date" query parameters
4. WHEN date parameters are provided THEN the API_Server SHALL filter records within the specified range
5. WHEN only start_date is provided THEN the API_Server SHALL return all records from that date forward
6. WHEN only end_date is provided THEN the API_Server SHALL return all records up to that date
7. WHEN invalid date format is provided THEN the API_Server SHALL return an HTTP 422 validation error
8. WHEN no records match the filter THEN the API_Server SHALL return an empty list with HTTP 200 status

### Requirement 7: Use Asynchronous HTTP Client

**User Story:** As a system architect, I want to use asynchronous HTTP requests for external API calls, so that the system can handle multiple requests efficiently without blocking.

#### Acceptance Criteria

1. WHEN making HTTP requests to Deribit API THEN the Deribit_Client SHALL use aiohttp library
2. WHEN multiple price fetches occur THEN the Deribit_Client SHALL handle them asynchronously
3. WHEN an HTTP connection is established THEN the Deribit_Client SHALL reuse connection pools for efficiency
4. WHEN the application shuts down THEN the Deribit_Client SHALL properly close all HTTP connections

### Requirement 8: Database Schema and Migrations

**User Story:** As a system administrator, I want a well-defined database schema with proper migrations, so that the database structure is version-controlled and reproducible.

#### Acceptance Criteria

1. THE Database SHALL have a table for storing price records
2. WHEN the database is initialized THEN the system SHALL create the required schema automatically
3. THE Database SHALL define appropriate column types for ticker (string), price (numeric), and timestamp (integer)
4. THE Database SHALL include appropriate indexes for query performance
5. WHEN querying by ticker THEN the Database SHALL use an index to optimize performance

### Requirement 9: Docker Containerization

**User Story:** As a system administrator, I want the application and database to run in separate Docker containers, so that deployment is consistent and portable across environments.

#### Acceptance Criteria

1. THE system SHALL provide a Docker container for the API_Server and Price_Tracker
2. THE system SHALL provide a Docker container for the PostgreSQL Database
3. WHEN containers are started THEN the system SHALL use Docker Compose for orchestration
4. WHEN the application container starts THEN the system SHALL wait for the Database container to be ready
5. WHEN containers communicate THEN the system SHALL use Docker networking

### Requirement 10: Unit Testing

**User Story:** As a developer, I want comprehensive unit tests for core functionality, so that I can verify correctness and prevent regressions.

#### Acceptance Criteria

1. THE system SHALL include unit tests for API endpoint handlers
2. THE system SHALL include unit tests for the Deribit_Client price fetching logic
3. THE system SHALL include unit tests for database operations
4. WHEN tests are executed THEN the system SHALL use a test database or mocks to avoid affecting production data
5. WHEN all tests pass THEN the system SHALL confirm that core functionality works correctly

### Requirement 11: Documentation and Deployment Guide

**User Story:** As a developer or system administrator, I want clear documentation on how to deploy and run the application, so that I can set up the system without confusion.

#### Acceptance Criteria

1. THE system SHALL include a README.md file with deployment instructions
2. WHEN reading the README THEN the documentation SHALL explain how to build and run Docker containers
3. WHEN reading the README THEN the documentation SHALL explain how to configure environment variables
4. WHEN reading the README THEN the documentation SHALL include a "Design Decisions" section explaining architectural choices
5. THE documentation SHALL explain how to run unit tests
6. THE documentation SHALL include API endpoint documentation with example requests

### Requirement 12: Clean Architecture and Code Quality

**User Story:** As a developer, I want the codebase to follow clean architecture principles and coding best practices, so that the code is maintainable and extensible.

#### Acceptance Criteria

1. THE system SHALL separate concerns into distinct layers (API, business logic, data access)
2. THE system SHALL avoid global variables except for application configuration
3. THE system SHALL use object-oriented programming principles where appropriate
4. THE system SHALL use clear and descriptive naming for classes, functions, and variables
5. THE system SHALL include type hints for function parameters and return values
6. THE system SHALL follow PEP 8 style guidelines for Python code
