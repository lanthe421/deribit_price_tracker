"""Тесты для улучшений Deribit клиента."""

import pytest
from src.clients.deribit_client import DeribitClient, SUPPORTED_TICKERS


class TestDeribitClientValidation:
    """Тесты валидации Deribit клиента."""

    def test_supported_tickers_constant(self):
        """Тест константы поддерживаемых тикеров."""
        assert SUPPORTED_TICKERS == ["btc_usd", "eth_usd"]
        assert len(SUPPORTED_TICKERS) == 2

    @pytest.mark.asyncio
    async def test_unsupported_ticker_validation(self):
        """Тест валидации неподдерживаемого тикера."""
        client = DeribitClient("https://test.deribit.com/api/v2", timeout=5)
        
        with pytest.raises(ValueError, match="Неподдерживаемый тикер"):
            await client.get_index_price("invalid_ticker")
        
        with pytest.raises(ValueError, match="Неподдерживаемый тикер"):
            await client.get_index_price("ltc_usd")
        
        await client.close()

    @pytest.mark.asyncio
    async def test_empty_ticker_validation(self):
        """Тест валидации пустого тикера."""
        client = DeribitClient("https://test.deribit.com/api/v2", timeout=5)
        
        with pytest.raises(ValueError, match="Тикер не может быть пустым"):
            await client.get_index_price("")
        
        with pytest.raises(ValueError, match="Тикер не может быть пустым"):
            await client.get_index_price("   ")
        
        await client.close()

    @pytest.mark.asyncio
    async def test_supported_ticker_validation(self):
        """Тест валидации поддерживаемых тикеров."""
        client = DeribitClient("https://test.deribit.com/api/v2", timeout=5)
        
        # Эти тикеры должны пройти валидацию (но могут не пройти API вызов)
        try:
            await client.get_index_price("btc_usd")
        except Exception as e:
            # Ожидаем ошибку API, но не ошибку валидации
            assert "Неподдерживаемый тикер" not in str(e)
        
        try:
            await client.get_index_price("eth_usd")
        except Exception as e:
            # Ожидаем ошибку API, но не ошибку валидации
            assert "Неподдерживаемый тикер" not in str(e)
        
        await client.close()