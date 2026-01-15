"""API маршруты для запросов цен."""

import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.clients.deribit_client import DeribitClient
from src.config import get_settings
from src.database import get_session
from src.repositories.price_repository import PriceRepository
from src.services.price_service import PriceService, ServiceError

logger = logging.getLogger(__name__)

router = APIRouter()


# Модели ответов
class PriceRecordResponse(BaseModel):
    """Модель ответа для одной записи цены."""

    ticker: str = Field(..., description="Идентификатор валютной пары")
    price: str = Field(..., description="Значение цены как строка для сохранения точности")
    timestamp: int = Field(..., description="UNIX timestamp в секундах")

    class Config:
        """Конфигурация Pydantic."""

        json_schema_extra = {
            "example": {
                "ticker": "btc_usd",
                "price": "45123.50000000",
                "timestamp": 1704067200,
            }
        }


def get_db_session(request: Request) -> Session:
    """
    Зависимость для получения сессии базы данных.

    Args:
        request: Объект запроса FastAPI

    Returns:
        Session: Сессия базы данных
    """
    session_gen = get_session(request.app.state.db_engine)
    return next(session_gen)


@asynccontextmanager
async def get_price_service(db_session: Session) -> AsyncGenerator[PriceService, None]:
    """
    Менеджер контекста для получения экземпляра PriceService с правильной очисткой ресурсов.

    Args:
        db_session: Сессия базы данных

    Yields:
        PriceService: Настроенный экземпляр сервиса с автоматической очисткой
    """
    settings = get_settings()

    # Создать репозиторий
    repository = PriceRepository(db_session)

    # Создать клиент Deribit
    deribit_client = DeribitClient(
        base_url=settings.DERIBIT_BASE_URL,
        timeout=settings.DERIBIT_TIMEOUT,
    )

    try:
        # Создать и вернуть сервис
        service = PriceService(repository, deribit_client)
        yield service
    finally:
        # Всегда закрывать клиент
        await deribit_client.close()


def convert_to_response(price_record: Any) -> PriceRecordResponse:
    """
    Конвертировать модель PriceRecord в формат ответа.

    Args:
        price_record: Модель базы данных PriceRecord

    Returns:
        PriceRecordResponse: Модель ответа API
    """
    return PriceRecordResponse(
        ticker=price_record.ticker,
        price=str(price_record.price),
        timestamp=price_record.timestamp,
    )


@router.get(
    "/prices/all",
    response_model=List[PriceRecordResponse],
    summary="Получить все записи цен для тикера",
    description="Получить все исторические записи цен для конкретного тикера криптовалюты",
)
async def get_all_prices(
    ticker: str = Query(
        ...,
        description="Идентификатор валютной пары (например, 'btc_usd', 'eth_usd')",
        example="btc_usd",
        regex="^(btc_usd|eth_usd)$",
    ),
    db_session: Session = Depends(get_db_session),
) -> List[PriceRecordResponse]:
    """
    Получить все записи цен для конкретного тикера.

    Args:
        ticker: Идентификатор валютной пары (обязательный)
        db_session: Сессия базы данных (внедряется)

    Returns:
        Список записей цен

    Raises:
        HTTPException: 422 если параметр ticker неверный
        HTTPException: 500 если операция сервиса не удалась
    """
    try:
        logger.info(f"GET /api/v1/prices/all - ticker={ticker}")

        # Использовать сервис с правильным управлением ресурсами
        async with get_price_service(db_session) as service:
            # Получить все цены
            records = service.get_all_prices(ticker)

            # Конвертировать в формат ответа
            response = [convert_to_response(record) for record in records]

            logger.info(f"Возвращаем {len(response)} записей цен для {ticker}")
            return response

    except ServiceError as e:
        logger.error(f"Ошибка сервиса в get_all_prices: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Неожиданная ошибка в get_all_prices: {e}")
        raise HTTPException(status_code=500, detail="Внутренняя ошибка сервера")


@router.get(
    "/prices/latest",
    response_model=PriceRecordResponse,
    summary="Получить последнюю цену для тикера",
    description="Получить самую последнюю запись цены для конкретного тикера криптовалюты",
)
async def get_latest_price(
    ticker: str = Query(
        ...,
        description="Идентификатор валютной пары (например, 'btc_usd', 'eth_usd')",
        example="btc_usd",
        regex="^(btc_usd|eth_usd)$",
    ),
    db_session: Session = Depends(get_db_session),
) -> PriceRecordResponse:
    """
    Получить последнюю запись цены для конкретного тикера.

    Args:
        ticker: Идентификатор валютной пары (обязательный)
        db_session: Сессия базы данных (внедряется)

    Returns:
        Последняя запись цены

    Raises:
        HTTPException: 404 если записи для тикера не существуют
        HTTPException: 422 если параметр ticker неверный
        HTTPException: 500 если операция сервиса не удалась
    """
    try:
        logger.info(f"GET /api/v1/prices/latest - ticker={ticker}")

        # Использовать сервис с правильным управлением ресурсами
        async with get_price_service(db_session) as service:
            # Получить последнюю цену
            record = service.get_latest_price(ticker)

            # Вернуть 404 если записи не существуют
            if record is None:
                logger.info(f"Записи цен для {ticker} не найдены")
                raise HTTPException(
                    status_code=404,
                    detail=f"Записи цен для тикера '{ticker}' не найдены",
                )

            # Конвертировать в формат ответа
            response = convert_to_response(record)

            logger.info(f"Возвращаем последнюю цену для {ticker}: ${response.price}")
            return response

    except HTTPException:
        # Повторно поднять HTTP исключения (например, 404)
        raise
    except ServiceError as e:
        logger.error(f"Ошибка сервиса в get_latest_price: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Неожиданная ошибка в get_latest_price: {e}")
        raise HTTPException(status_code=500, detail="Внутренняя ошибка сервера")


@router.get(
    "/prices/filter",
    response_model=List[PriceRecordResponse],
    summary="Получить записи цен с фильтром по диапазону дат",
    description="Получить записи цен для тикера в опциональном диапазоне дат",
)
async def get_prices_by_filter(
    ticker: str = Query(
        ...,
        description="Идентификатор валютной пары (например, 'btc_usd', 'eth_usd')",
        example="btc_usd",
        regex="^(btc_usd|eth_usd)$",
    ),
    start_date: Optional[int] = Query(
        None,
        description="Начальный timestamp (UNIX секунды), включительно",
        example=1704067200,
        ge=0,
    ),
    end_date: Optional[int] = Query(
        None,
        description="Конечный timestamp (UNIX секунды), включительно",
        example=1704153600,
        ge=0,
    ),
    db_session: Session = Depends(get_db_session),
) -> List[PriceRecordResponse]:
    """
    Получить записи цен с фильтром по тикеру и опциональному диапазону дат.

    Args:
        ticker: Идентификатор валютной пары (обязательный)
        start_date: Начальный timestamp в UNIX секундах (опциональный)
        end_date: Конечный timestamp в UNIX секундах (опциональный)
        db_session: Сессия базы данных (внедряется)

    Returns:
        Список записей цен в диапазоне дат

    Raises:
        HTTPException: 422 если параметры неверные
        HTTPException: 500 если операция сервиса не удалась
    """
    try:
        logger.info(
            f"GET /api/v1/prices/filter - ticker={ticker}, "
            f"start_date={start_date}, end_date={end_date}"
        )

        # Проверить диапазон дат если оба предоставлены
        if start_date is not None and end_date is not None:
            if start_date > end_date:
                raise HTTPException(
                    status_code=422,
                    detail="start_date должен быть меньше или равен end_date",
                )

        # Использовать сервис с правильным управлением ресурсами
        async with get_price_service(db_session) as service:
            # Получить отфильтрованные цены
            records = service.get_prices_by_date_range(ticker, start_date, end_date)

            # Конвертировать в формат ответа
            response = [convert_to_response(record) for record in records]

            logger.info(f"Возвращаем {len(response)} отфильтрованных записей цен для {ticker}")
            return response

    except HTTPException:
        # Повторно поднять HTTP исключения (например, 422)
        raise
    except ServiceError as e:
        logger.error(f"Ошибка сервиса в get_prices_by_filter: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Неожиданная ошибка в get_prices_by_filter: {e}")
        raise HTTPException(status_code=500, detail="Внутренняя ошибка сервера")
