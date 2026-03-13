"""Это модуль с фикстурами для пайтеста."""

import asyncio
from pathlib import Path
from typing import Generator

import httpx
import pytest
import pytest_asyncio
from dotenv import load_dotenv
from icecream import ic
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

from src.configurations.settings import settings  # noqa: E402
from src.models import books, sellers  # noqa
from src.models.base import BaseModel
from src.models.books import Book  # noqa F401
from src.models.sellers import Seller  # noqa F401

async_test_engine = create_async_engine(
    settings.database_test_url,
    echo=False,
)

async_test_session = async_sessionmaker(async_test_engine, expire_on_commit=False, autoflush=False)


@pytest_asyncio.fixture(scope="session")
def event_loop() -> Generator:
    loop = asyncio.get_event_loop()
    yield loop
    try:
        loop.close()
    except Exception as e:
        ic(e)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def create_tables() -> None:
    async with async_test_engine.begin() as connection:
        await connection.run_sync(BaseModel.metadata.drop_all)
        await connection.run_sync(BaseModel.metadata.create_all)


@pytest_asyncio.fixture(scope="function")
async def db_session():
    async with async_test_engine.connect() as connection:
        async with async_test_session(bind=connection) as session:
            yield session
            await session.rollback()


@pytest.fixture(scope="function")
def override_get_async_session(db_session):
    async def _override_get_async_session():
        yield db_session

    return _override_get_async_session


@pytest.fixture(scope="function")
def test_app(override_get_async_session):
    from src.configurations.database import get_async_session
    from src.main import app

    app.dependency_overrides[get_async_session] = override_get_async_session

    return app


@pytest_asyncio.fixture(scope="function")
async def async_client(test_app):
    transport = httpx.ASGITransport(app=test_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as test_client:
        yield test_client


@pytest_asyncio.fixture(scope="function")
async def seller_fixture(db_session):
    """Создаёт тестового продавца и возвращает его."""
    seller = Seller(
        first_name="Ivan",
        last_name="Petrov",
        e_mail="ivan@example.com",
        password="secret123",
    )
    db_session.add(seller)
    await db_session.flush()
    return seller


@pytest_asyncio.fixture(scope="function")
async def auth_token(seller_fixture, async_client):
    """Получает JWT токен для тестового продавца."""
    response = await async_client.post(
        "/api/v1/token/",
        json={"email": seller_fixture.e_mail, "password": seller_fixture.password},
    )
    return response.json()["access_token"]
