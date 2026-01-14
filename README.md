# Deribit Price Tracker

A cryptocurrency price tracking system that integrates with the Deribit exchange API to periodically fetch BTC_USD and ETH_USD index prices, store them in PostgreSQL, and provide a REST API for querying historical price data.

## Features

- Periodic price fetching every 60 seconds using Celery Beat
- REST API for querying historical price data with filtering capabilities
- PostgreSQL database for reliable data storage with optimized indexes
- Asynchronous HTTP client for efficient API calls
- Docker containerization for easy deployment
- Comprehensive testing with unit and property-based tests
- Clean architecture with separated concerns (API, Service, Repository layers)
- Type-safe implementation with full type hints
- Automatic API documentation with OpenAPI/Swagger

## Prerequisites

- Docker and Docker Compose (recommended for deployment)
- Python 3.11+ (for local development)
- PostgreSQL 15+ (included in Docker setup)
- Redis 7+ (included in Docker setup)

## Installation

### Using Docker (Recommended)

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd deribit-price-tracker
   ```

2. Copy the example environment file and configure:
   ```bash
   cp .env.example .env
   ```

3. Build and start the containers:
   ```bash
   docker-compose up --build
   ```

The application will start with all required services:
- FastAPI server on `http://localhost:8000`
- PostgreSQL database on `localhost:5432`
- Redis broker on `localhost:6379`
- Celery worker for background tasks
- Celery Beat for periodic scheduling

### Local Development

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd deribit-price-tracker
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up PostgreSQL and Redis (must be running separately)

5. Copy the example environment file and configure:
   ```bash
   cp .env.example .env
   # Edit .env with your local database and Redis URLs
   ```

6. Initialize the database:
   ```bash
   python -c "from src.database import create_tables; create_tables()"
   ```

7. Run the application components separately:
   ```bash
   # Terminal 1: Start FastAPI server
   uvicorn src.main:app --reload
   
   # Terminal 2: Start Celery worker
   celery -A src.celery_app worker --loglevel=info
   
   # Terminal 3: Start Celery Beat scheduler
   celery -A src.celery_app beat --loglevel=info
   ```

## Project Structure

```
.
├── src/
│   ├── api/              # FastAPI application and routes
│   │   └── routes/       # API endpoint definitions
│   ├── clients/          # External API clients (Deribit)
│   ├── models/           # Data models and schemas
│   ├── repositories/     # Database access layer
│   └── services/         # Business logic layer
├── tests/
│   ├── unit/             # Unit tests
│   └── property/         # Property-based tests
├── docker/               # Docker-related files
├── requirements.txt      # Python dependencies
└── .env.example          # Example environment configuration
```

## Configuration

The application uses environment variables for configuration. Copy `.env.example` to `.env` and configure the following:

### Required Environment Variables

```bash
# Database Configuration
DATABASE_URL=postgresql://user:password@localhost:5432/deribit_tracker

# Celery Configuration
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Deribit API Configuration
DERIBIT_BASE_URL=https://www.deribit.com/api/v2
DERIBIT_TIMEOUT=10

# Application Configuration
LOG_LEVEL=INFO
```

### Docker Environment Variables

When using Docker Compose, the following defaults are used:

```bash
DATABASE_URL=postgresql://postgres:postgres@db:5432/deribit_tracker
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

### Configuration Options

- **DATABASE_URL**: PostgreSQL connection string in format `postgresql://user:password@host:port/database`
- **CELERY_BROKER_URL**: Redis URL for Celery message broker
- **CELERY_RESULT_BACKEND**: Redis URL for storing Celery task results
- **DERIBIT_BASE_URL**: Base URL for Deribit API (default: `https://www.deribit.com/api/v2`)
- **DERIBIT_TIMEOUT**: HTTP request timeout in seconds (default: 10)
- **LOG_LEVEL**: Logging level - DEBUG, INFO, WARNING, ERROR, or CRITICAL (default: INFO)

## Usage

### Starting the Application

#### With Docker Compose

```bash
# Start all services
docker-compose up

# Start in detached mode
docker-compose up -d

# View logs
docker-compose logs -f

# Stop all services
docker-compose down
```

#### Without Docker

Ensure PostgreSQL and Redis are running, then start each component:

```bash
# Terminal 1: API Server
uvicorn src.main:app --host 0.0.0.0 --port 8000

# Terminal 2: Celery Worker
celery -A src.celery_app worker --loglevel=info

# Terminal 3: Celery Beat Scheduler
celery -A src.celery_app beat --loglevel=info
```

### Accessing the API

Once the application is running, you can access:

- **API Base URL**: `http://localhost:8000`
- **Interactive API Documentation (Swagger)**: `http://localhost:8000/docs`
- **Alternative API Documentation (ReDoc)**: `http://localhost:8000/redoc`

### API Endpoints

#### 1. Get All Price Records

Retrieve all historical price records for a specific cryptocurrency ticker.

**Endpoint**: `GET /api/v1/prices/all`

**Query Parameters**:
- `ticker` (required): Cryptocurrency pair - `btc_usd` or `eth_usd`

**Example Request**:
```bash
curl "http://localhost:8000/api/v1/prices/all?ticker=btc_usd"
```

**Example Response**:
```json
[
  {
    "id": 1,
    "ticker": "btc_usd",
    "price": "45123.50000000",
    "timestamp": 1704067200,
    "created_at": "2024-01-01T00:00:00"
  },
  {
    "id": 2,
    "ticker": "btc_usd",
    "price": "45150.25000000",
    "timestamp": 1704067260,
    "created_at": "2024-01-01T00:01:00"
  }
]
```

**Status Codes**:
- `200 OK`: Success (returns empty array if no records found)
- `422 Unprocessable Entity`: Missing or invalid ticker parameter

#### 2. Get Latest Price

Retrieve the most recent price record for a specific cryptocurrency ticker.

**Endpoint**: `GET /api/v1/prices/latest`

**Query Parameters**:
- `ticker` (required): Cryptocurrency pair - `btc_usd` or `eth_usd`

**Example Request**:
```bash
curl "http://localhost:8000/api/v1/prices/latest?ticker=eth_usd"
```

**Example Response**:
```json
{
  "id": 150,
  "ticker": "eth_usd",
  "price": "2345.75000000",
  "timestamp": 1704067800,
  "created_at": "2024-01-01T00:10:00"
}
```

**Status Codes**:
- `200 OK`: Success
- `404 Not Found`: No records exist for the specified ticker
- `422 Unprocessable Entity`: Missing or invalid ticker parameter

#### 3. Get Filtered Price Records

Retrieve price records filtered by date range.

**Endpoint**: `GET /api/v1/prices/filter`

**Query Parameters**:
- `ticker` (required): Cryptocurrency pair - `btc_usd` or `eth_usd`
- `start_date` (optional): Start timestamp in UNIX seconds (inclusive)
- `end_date` (optional): End timestamp in UNIX seconds (inclusive)

**Example Request**:
```bash
# Get all prices from a specific date forward
curl "http://localhost:8000/api/v1/prices/filter?ticker=btc_usd&start_date=1704067200"

# Get all prices up to a specific date
curl "http://localhost:8000/api/v1/prices/filter?ticker=btc_usd&end_date=1704153600"

# Get prices within a date range
curl "http://localhost:8000/api/v1/prices/filter?ticker=btc_usd&start_date=1704067200&end_date=1704153600"
```

**Example Response**:
```json
[
  {
    "id": 1,
    "ticker": "btc_usd",
    "price": "45123.50000000",
    "timestamp": 1704067200,
    "created_at": "2024-01-01T00:00:00"
  },
  {
    "id": 2,
    "ticker": "btc_usd",
    "price": "45150.25000000",
    "timestamp": 1704067260,
    "created_at": "2024-01-01T00:01:00"
  }
]
```

**Status Codes**:
- `200 OK`: Success (returns empty array if no records match filter)
- `422 Unprocessable Entity`: Missing ticker or invalid date format

### Example Usage Scenarios

#### Monitor Real-Time Prices

Wait for the Celery scheduler to fetch prices (runs every 60 seconds), then query the latest:

```bash
# Wait 1-2 minutes after starting the application
sleep 120

# Check latest BTC price
curl "http://localhost:8000/api/v1/prices/latest?ticker=btc_usd"

# Check latest ETH price
curl "http://localhost:8000/api/v1/prices/latest?ticker=eth_usd"
```

#### Analyze Historical Data

```bash
# Get all historical BTC prices
curl "http://localhost:8000/api/v1/prices/all?ticker=btc_usd" | jq

# Get prices from the last hour (adjust timestamp to current time - 3600)
curl "http://localhost:8000/api/v1/prices/filter?ticker=btc_usd&start_date=$(date -d '1 hour ago' +%s)"

# Get prices from a specific day
curl "http://localhost:8000/api/v1/prices/filter?ticker=eth_usd&start_date=1704067200&end_date=1704153600"
```

## Development

### Running Tests

The project includes both unit tests and property-based tests using pytest and Hypothesis.

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run unit tests only
pytest tests/unit/

# Run property-based tests only
pytest tests/property/

# Run with coverage report
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_config.py

# Run tests matching a pattern
pytest -k "test_integration"
```

### Property-Based Testing

Property-based tests use Hypothesis to generate random test cases and verify universal properties:

```bash
# Run property tests with more examples
pytest tests/property/ --hypothesis-show-statistics

# Run with specific seed for reproducibility
pytest tests/property/ --hypothesis-seed=12345
```

### Code Quality

```bash
# Format code with black
black src/ tests/

# Check types with mypy
mypy src/

# Lint with flake8
flake8 src/ tests/

# Run all quality checks
black src/ tests/ && mypy src/ && flake8 src/ tests/
```

### Running Tests in Docker

```bash
# Run tests inside Docker container
docker-compose run --rm app pytest

# Run with coverage
docker-compose run --rm app pytest --cov=src
```

## Design Decisions

This section explains the key architectural and technology choices made in building the Deribit Price Tracker.

### Why FastAPI?

FastAPI was chosen for several compelling reasons:

- **Automatic API Documentation**: FastAPI automatically generates interactive OpenAPI (Swagger) documentation, making it easy for developers to explore and test the API without writing additional documentation code.
- **Built-in Request Validation**: Using Pydantic models, FastAPI validates request parameters automatically and returns clear error messages for invalid inputs, reducing boilerplate validation code.
- **Excellent Async Support**: FastAPI is built on Starlette and supports async/await natively, making it perfect for I/O-bound operations like database queries and external API calls.
- **Modern and Fast**: FastAPI is one of the fastest Python web frameworks available, with performance comparable to Node.js and Go frameworks.
- **Great Developer Experience**: Type hints, automatic completion in IDEs, and clear error messages make development faster and more enjoyable.

### Why Celery for Scheduling?

Celery was selected as the task scheduling solution because:

- **Production-Ready**: Celery is a mature, battle-tested distributed task queue used by thousands of companies in production environments.
- **Celery Beat for Periodic Tasks**: Celery Beat provides robust periodic task scheduling with cron-like capabilities, perfect for our 60-second price fetching requirement.
- **Reliability and Monitoring**: Celery provides built-in retry mechanisms, task result tracking, and monitoring capabilities through tools like Flower.
- **Scalability**: Celery can scale horizontally by adding more worker processes or machines, allowing the system to handle increased load.
- **Flexible Backend Support**: Celery supports multiple message brokers (Redis, RabbitMQ) and result backends, providing flexibility in deployment architecture.

### Why PostgreSQL?

PostgreSQL was chosen as the database for several reasons:

- **ACID Guarantees**: PostgreSQL provides full ACID (Atomicity, Consistency, Isolation, Durability) compliance, ensuring data integrity for financial data.
- **Excellent Performance**: PostgreSQL handles time-series data efficiently and provides powerful indexing capabilities for fast queries.
- **Rich Data Types**: Native support for numeric types with arbitrary precision prevents floating-point errors in financial calculations.
- **Reliability**: PostgreSQL is known for its stability and data integrity, making it ideal for storing critical price data.
- **Advanced Features**: Support for complex queries, JSON data, full-text search, and other advanced features provides flexibility for future enhancements.

### Why aiohttp?

aiohttp was selected as the HTTP client library because:

- **True Async Support**: aiohttp provides genuine asynchronous HTTP requests, allowing the application to handle multiple concurrent API calls without blocking.
- **Connection Pooling**: aiohttp automatically manages connection pools, reusing connections for better performance and reduced overhead.
- **Non-Blocking I/O**: Asynchronous operations prevent the Celery worker from blocking while waiting for API responses, improving overall system throughput.
- **Efficient Resource Usage**: Async I/O uses fewer system resources compared to thread-based approaches, allowing more concurrent operations with less memory.
- **Well-Maintained**: aiohttp is actively maintained and widely used in the Python async ecosystem.

### Clean Architecture Approach

The application follows clean architecture principles with separated layers:

- **Testability**: Each layer (Repository, Service, API) can be tested independently using mocks or test doubles, making unit testing straightforward.
- **Maintainability**: Changes to one layer don't cascade to others. For example, switching from PostgreSQL to MongoDB would only require changes in the Repository layer.
- **Extensibility**: New features can be added without modifying existing code. New API endpoints can be added without touching the service or repository layers.
- **Clear Responsibilities**: Each layer has a single, well-defined responsibility:
  - **Repository Layer**: Database operations and data access
  - **Service Layer**: Business logic and coordination
  - **API Layer**: HTTP request handling and response formatting
- **Understandability**: Developers can quickly understand the codebase by following the clear separation of concerns.

### Why Decimal for Prices?

The `Decimal` type is used for all price values instead of `float`:

- **Precision**: Floating-point arithmetic has inherent precision issues (e.g., `0.1 + 0.2 != 0.3` in binary floating-point). This is unacceptable for financial data.
- **Exact Representation**: Decimal provides exact decimal representation, preventing rounding errors that could accumulate over time.
- **Financial Standards**: Using Decimal aligns with financial industry best practices for handling monetary values.
- **Database Compatibility**: PostgreSQL's `NUMERIC` type maps naturally to Python's `Decimal`, ensuring consistency between application and database.

### Docker Compose Setup

Docker Compose was chosen for orchestration because:

- **Simplified Multi-Container Management**: Docker Compose allows defining all services (app, database, Redis, Celery workers) in a single `docker-compose.yml` file.
- **Consistent Environments**: Docker ensures the application runs identically across development, testing, and production environments, eliminating "works on my machine" issues.
- **Easy Networking**: Docker Compose automatically creates a network for containers to communicate, simplifying service discovery.
- **Dependency Management**: The `depends_on` directive ensures services start in the correct order (database before application).
- **Volume Management**: Persistent volumes ensure database data survives container restarts.
- **One-Command Deployment**: `docker-compose up` starts the entire application stack with a single command.

### No Global Variables Approach

The codebase avoids global variables (except for application configuration) because:

- **Hidden Dependencies**: Global variables create hidden dependencies that make code harder to understand and test.
- **Testing Difficulties**: Global state makes unit testing challenging because tests can interfere with each other through shared state.
- **Race Conditions**: In concurrent environments (like Celery workers), global variables can cause race conditions and unpredictable behavior.
- **Explicit Dependencies**: Dependency injection through constructors makes dependencies explicit and visible, improving code clarity.
- **Easier Mocking**: When dependencies are passed as parameters, they can be easily replaced with mocks or test doubles during testing.

### Type Hints Usage

The entire codebase uses Python type hints because:

- **Static Type Checking**: Tools like mypy can catch type-related bugs before runtime, reducing errors in production.
- **Better IDE Support**: Type hints enable intelligent code completion, refactoring tools, and inline documentation in modern IDEs.
- **Self-Documenting Code**: Type hints serve as inline documentation, making it clear what types functions expect and return.
- **Easier Refactoring**: When changing function signatures, type checkers immediately identify all places that need updates.
- **Team Collaboration**: Type hints make it easier for team members to understand code without reading implementation details.

### Pydantic for Configuration

Pydantic is used for configuration management because:

- **Automatic Validation**: Pydantic validates environment variables at startup and provides clear error messages for missing or invalid configuration.
- **Type Conversion**: Pydantic automatically converts string environment variables to appropriate types (int, bool, etc.).
- **Default Values**: Pydantic allows specifying default values for optional configuration, reducing configuration burden.
- **Environment File Support**: Built-in support for `.env` files makes local development configuration simple.
- **IDE Support**: Pydantic models work seamlessly with type hints, providing autocomplete and type checking for configuration access.
- **Fail-Fast Behavior**: Configuration errors are caught at application startup rather than during runtime, preventing partial deployments with invalid configuration.

## License

MIT
