"""FastAPI application setup and configuration."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import prices
from src.config import get_settings
from src.database import initialize_database

# Configure logging
settings = get_settings()
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for FastAPI application.
    
    Handles startup and shutdown events for the application.
    
    Args:
        app: FastAPI application instance
    """
    # Startup
    logger.info("Starting up Deribit Price Tracker API...")
    
    try:
        # Initialize database
        engine = initialize_database()
        app.state.db_engine = engine
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise
    
    logger.info("Application startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Deribit Price Tracker API...")
    
    if hasattr(app.state, "db_engine"):
        app.state.db_engine.dispose()
        logger.info("Database connections closed")
    
    logger.info("Application shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="Deribit Price Tracker API",
    description="REST API for querying cryptocurrency price data from Deribit exchange",
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(prices.router, prefix="/api/v1", tags=["prices"])


@app.get("/", tags=["health"])
async def root():
    """
    Root endpoint for health check.
    
    Returns:
        dict: Simple health check response
    """
    return {
        "status": "healthy",
        "service": "Deribit Price Tracker API",
        "version": "1.0.0",
    }


@app.get("/health", tags=["health"])
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        dict: Health status of the application
    """
    return {"status": "healthy"}
