"""Database connection and session management."""

import logging
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from src.config import get_settings
from src.models import Base

logger = logging.getLogger(__name__)


def get_engine() -> Engine:
    """
    Create and return SQLAlchemy engine.
    
    Returns:
        Engine: SQLAlchemy engine instance
    """
    settings = get_settings()
    engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,  # Enable connection health checks
        pool_size=5,
        max_overflow=10,
        echo=settings.LOG_LEVEL == "DEBUG",
    )
    return engine


def get_session_factory(engine: Engine) -> sessionmaker:
    """
    Create and return session factory.
    
    Args:
        engine: SQLAlchemy engine instance
        
    Returns:
        sessionmaker: Session factory for creating database sessions
    """
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_session(engine: Engine) -> Generator[Session, None, None]:
    """
    Get database session with automatic cleanup.
    
    This is a generator function that yields a database session
    and ensures proper cleanup after use.
    
    Args:
        engine: SQLAlchemy engine instance
        
    Yields:
        Session: Database session
    """
    SessionFactory = get_session_factory(engine)
    session = SessionFactory()
    try:
        yield session
    finally:
        session.close()


def create_tables(engine: Engine) -> None:
    """
    Create all database tables defined in models.
    
    This function creates all tables that are defined in the SQLAlchemy
    models. It's idempotent - running it multiple times won't cause errors
    if tables already exist.
    
    Args:
        engine: SQLAlchemy engine instance
        
    Raises:
        OperationalError: If database connection fails
    """
    try:
        logger.info("Creating database tables...")
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except OperationalError as e:
        logger.error(f"Failed to create database tables: {e}")
        raise


def check_database_connection(engine: Engine) -> bool:
    """
    Check if database connection is healthy.
    
    This function attempts to execute a simple query to verify
    that the database connection is working properly.
    
    Args:
        engine: SQLAlchemy engine instance
        
    Returns:
        bool: True if connection is healthy, False otherwise
    """
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        logger.info("Database connection is healthy")
        return True
    except OperationalError as e:
        logger.error(f"Database connection check failed: {e}")
        return False


def initialize_database() -> Engine:
    """
    Initialize database: create engine, check connection, and create tables.
    
    This is a convenience function that performs all necessary steps
    to set up the database for the application.
    
    Returns:
        Engine: SQLAlchemy engine instance
        
    Raises:
        OperationalError: If database connection or table creation fails
    """
    engine = get_engine()
    
    # Check database connection
    if not check_database_connection(engine):
        raise OperationalError(
            "Failed to connect to database",
            params=None,
            orig=None,
        )
    
    # Create tables
    create_tables(engine)
    
    return engine
