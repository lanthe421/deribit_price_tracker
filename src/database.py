"""Подключение к базе данных и управление сессиями."""

import logging
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from src.config import get_settings
from src.models.price_record import Base

logger = logging.getLogger(__name__)


def get_engine() -> Engine:
    """
    Создать и вернуть SQLAlchemy engine.

    Returns:
        Engine: Экземпляр SQLAlchemy engine
    """
    settings = get_settings()
    engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,  # Включить проверки состояния подключения
        pool_size=5,
        max_overflow=10,
        echo=settings.LOG_LEVEL == "DEBUG",
    )
    return engine


def get_session_factory(engine: Engine) -> sessionmaker[Session]:
    """
    Создать и вернуть фабрику сессий.

    Args:
        engine: Экземпляр SQLAlchemy engine

    Returns:
        sessionmaker: Фабрика сессий для создания сессий базы данных
    """
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_session(engine: Engine) -> Generator[Session, None, None]:
    """
    Получить сессию базы данных с автоматической очисткой.

    Это генераторная функция, которая возвращает сессию базы данных
    и обеспечивает правильную очистку после использования.

    Args:
        engine: Экземпляр SQLAlchemy engine

    Yields:
        Session: Сессия базы данных
    """
    SessionFactory = get_session_factory(engine)
    session = SessionFactory()
    try:
        yield session
    finally:
        session.close()


def create_tables(engine: Engine) -> None:
    """
    Создать все таблицы базы данных, определенные в моделях.

    Эта функция создает все таблицы, которые определены в SQLAlchemy
    моделях. Она идемпотентна - многократный запуск не вызовет ошибок,
    если таблицы уже существуют.

    Args:
        engine: Экземпляр SQLAlchemy engine

    Raises:
        OperationalError: Если подключение к базе данных не удалось
    """
    try:
        logger.info("Создание таблиц базы данных...")
        Base.metadata.create_all(bind=engine)
        logger.info("Таблицы базы данных успешно созданы")
    except OperationalError as e:
        logger.error(f"Не удалось создать таблицы базы данных: {e}")
        raise


def check_database_connection(engine: Engine) -> bool:
    """
    Проверить, работает ли подключение к базе данных.

    Эта функция пытается выполнить простой запрос для проверки
    того, что подключение к базе данных работает правильно.

    Args:
        engine: Экземпляр SQLAlchemy engine

    Returns:
        bool: True если подключение работает, False в противном случае
    """
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        logger.info("Подключение к базе данных работает")
        return True
    except OperationalError as e:
        logger.error(f"Проверка подключения к базе данных не удалась: {e}")
        return False


def initialize_database() -> Engine:
    """
    Инициализировать базу данных: создать engine, проверить подключение и создать таблицы.

    Это удобная функция, которая выполняет все необходимые шаги
    для настройки базы данных для приложения.

    Returns:
        Engine: Экземпляр SQLAlchemy engine

    Raises:
        OperationalError: Если подключение к базе данных или создание таблиц не удалось
    """
    engine = get_engine()

    # Проверить подключение к базе данных
    if not check_database_connection(engine):
        raise OperationalError(
            "Не удалось подключиться к базе данных",
            params=None,
            orig=Exception("Подключение к базе данных не удалось"),
        )

    # Создать таблицы
    create_tables(engine)

    return engine
