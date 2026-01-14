"""Integration tests for core data flow."""

import asyncio
import os
from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.clients.deribit_client import DeribitClient
from src.database import create_tables, get_session_factory
from src.models.price_record import Base, PriceRecord
from src.repositories.price_repository import PriceRepository
from src.services.price_service import PriceService


@pytest.fixture(scope="function")
def test_engine():
    """Create a test database engine using SQLite in-memory."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    create_tables(engine)
    yield engine
    engine.dispose()


@pytest.fixture(scope="function")
def test_session(test_engine):
    """Create a test database session."""
    SessionFactory = get_session_factory(test_engine)
    session = SessionFactory()
    yield session
    session.close()


@pytest.fixture(scope="function")
def price_repository(test_session):
    """Create a PriceRepository instance with test session."""
    return PriceRepository(test_session)


@pytest.fixture(scope="function")
def deribit_client():
    """Create a DeribitClient instance."""
    client = DeribitClient(
        base_url="https://www.deribit.com/api/v2",
        timeout=10
    )
    yield client
    # Cleanup
    asyncio.run(client.close())


@pytest.fixture(scope="function")
def price_service(price_repository, deribit_client):
    """Create a PriceService instance."""
    return PriceService(price_repository, deribit_client)


def test_repository_save_and_retrieve(price_repository):
    """Test saving and retrieving price records from repository."""
    # Create a price record
    price_record = PriceRecord(
        ticker="btc_usd",
        price=Decimal("45000.50"),
        timestamp=1704067200,
    )
    
    # Save the record
    saved_record = price_repository.save_price(price_record)
    
    # Verify it was saved with an ID
    assert saved_record.id is not None
    assert saved_record.ticker == "btc_usd"
    assert saved_record.price == Decimal("45000.50")
    assert saved_record.timestamp == 1704067200
    
    # Retrieve all records for the ticker
    all_records = price_repository.get_all_by_ticker("btc_usd")
    assert len(all_records) == 1
    assert all_records[0].id == saved_record.id
    
    # Retrieve latest record
    latest_record = price_repository.get_latest_by_ticker("btc_usd")
    assert latest_record is not None
    assert latest_record.id == saved_record.id


def test_repository_multiple_records(price_repository):
    """Test repository with multiple price records."""
    # Create multiple records with different timestamps
    records = [
        PriceRecord(ticker="btc_usd", price=Decimal("45000.00"), timestamp=1704067200),
        PriceRecord(ticker="btc_usd", price=Decimal("45100.00"), timestamp=1704067260),
        PriceRecord(ticker="btc_usd", price=Decimal("45200.00"), timestamp=1704067320),
        PriceRecord(ticker="eth_usd", price=Decimal("2500.00"), timestamp=1704067200),
    ]
    
    # Save all records
    for record in records:
        price_repository.save_price(record)
    
    # Test get_all_by_ticker
    btc_records = price_repository.get_all_by_ticker("btc_usd")
    assert len(btc_records) == 3
    
    eth_records = price_repository.get_all_by_ticker("eth_usd")
    assert len(eth_records) == 1
    
    # Test get_latest_by_ticker
    latest_btc = price_repository.get_latest_by_ticker("btc_usd")
    assert latest_btc.price == Decimal("45200.00")
    assert latest_btc.timestamp == 1704067320
    
    # Test get_by_ticker_and_date_range
    filtered_records = price_repository.get_by_ticker_and_date_range(
        ticker="btc_usd",
        start_date=1704067260,
        end_date=1704067320
    )
    assert len(filtered_records) == 2
    assert filtered_records[0].timestamp == 1704067260
    assert filtered_records[1].timestamp == 1704067320


def test_repository_date_range_filtering(price_repository):
    """Test date range filtering with various scenarios."""
    # Create records with different timestamps
    records = [
        PriceRecord(ticker="btc_usd", price=Decimal("45000.00"), timestamp=1704067200),
        PriceRecord(ticker="btc_usd", price=Decimal("45100.00"), timestamp=1704067260),
        PriceRecord(ticker="btc_usd", price=Decimal("45200.00"), timestamp=1704067320),
    ]
    
    for record in records:
        price_repository.save_price(record)
    
    # Test with only start_date
    records_from_start = price_repository.get_by_ticker_and_date_range(
        ticker="btc_usd",
        start_date=1704067260
    )
    assert len(records_from_start) == 2
    
    # Test with only end_date
    records_to_end = price_repository.get_by_ticker_and_date_range(
        ticker="btc_usd",
        end_date=1704067260
    )
    assert len(records_to_end) == 2
    
    # Test with both start_date and end_date
    records_in_range = price_repository.get_by_ticker_and_date_range(
        ticker="btc_usd",
        start_date=1704067260,
        end_date=1704067260
    )
    assert len(records_in_range) == 1
    assert records_in_range[0].timestamp == 1704067260


def test_repository_empty_results(price_repository):
    """Test repository returns empty results for non-existent ticker."""
    # Query non-existent ticker
    all_records = price_repository.get_all_by_ticker("non_existent")
    assert len(all_records) == 0
    
    latest_record = price_repository.get_latest_by_ticker("non_existent")
    assert latest_record is None
    
    filtered_records = price_repository.get_by_ticker_and_date_range(
        ticker="non_existent",
        start_date=1704067200,
        end_date=1704067320
    )
    assert len(filtered_records) == 0


@pytest.mark.asyncio
async def test_deribit_client_fetch_price(deribit_client):
    """Test fetching price from Deribit API (real API call)."""
    # Fetch BTC price
    index_price = await deribit_client.get_index_price("btc_usd")
    
    # Verify response structure
    assert index_price.ticker == "btc_usd"
    assert index_price.price > 0
    assert index_price.timestamp > 0
    
    # Verify price is a Decimal
    assert isinstance(index_price.price, Decimal)


@pytest.mark.asyncio
async def test_service_fetch_and_store(price_service):
    """Test complete data flow: fetch from API and store in database."""
    # Fetch and store BTC price
    saved_record = await price_service.fetch_and_store_price("btc_usd")
    
    # Verify record was saved
    assert saved_record.id is not None
    assert saved_record.ticker == "btc_usd"
    assert saved_record.price > 0
    assert saved_record.timestamp > 0
    
    # Verify we can retrieve it
    latest_price = price_service.get_latest_price("btc_usd")
    assert latest_price is not None
    assert latest_price.id == saved_record.id
    assert latest_price.price == saved_record.price


@pytest.mark.asyncio
async def test_service_multiple_tickers(price_service):
    """Test fetching and storing multiple tickers."""
    # Fetch and store both BTC and ETH
    btc_record = await price_service.fetch_and_store_price("btc_usd")
    eth_record = await price_service.fetch_and_store_price("eth_usd")
    
    # Verify both were saved
    assert btc_record.ticker == "btc_usd"
    assert eth_record.ticker == "eth_usd"
    
    # Verify we can retrieve them separately
    btc_prices = price_service.get_all_prices("btc_usd")
    eth_prices = price_service.get_all_prices("eth_usd")
    
    assert len(btc_prices) == 1
    assert len(eth_prices) == 1
    assert btc_prices[0].ticker == "btc_usd"
    assert eth_prices[0].ticker == "eth_usd"


def test_service_query_operations(price_service, price_repository):
    """Test service layer query operations."""
    # Manually insert some test data
    records = [
        PriceRecord(ticker="btc_usd", price=Decimal("45000.00"), timestamp=1704067200),
        PriceRecord(ticker="btc_usd", price=Decimal("45100.00"), timestamp=1704067260),
        PriceRecord(ticker="btc_usd", price=Decimal("45200.00"), timestamp=1704067320),
    ]
    
    for record in records:
        price_repository.save_price(record)
    
    # Test get_all_prices
    all_prices = price_service.get_all_prices("btc_usd")
    assert len(all_prices) == 3
    
    # Test get_latest_price
    latest_price = price_service.get_latest_price("btc_usd")
    assert latest_price.price == Decimal("45200.00")
    
    # Test get_prices_by_date_range
    filtered_prices = price_service.get_prices_by_date_range(
        ticker="btc_usd",
        start_date=1704067260,
        end_date=1704067320
    )
    assert len(filtered_prices) == 2
