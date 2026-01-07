import pytest
import asyncio
import sys
import os
from pathlib import Path

# Добавляем корень проекта в путь
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from main import app
from app.db.database import Base
from app.db.session import get_db  # ← ИЗМЕНИТЕ ЭТУ СТРОКУ!
from app.core.security import hash_password

# Тестовая база данных
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    poolclass=StaticPool,
    connect_args={"check_same_thread": False}
)

AsyncTestingSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False
)


# ФИКС: Правильная фикстура event_loop
@pytest.fixture(scope="session")
def event_loop():
    """Event loop для тестов"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop
    loop.close()


# ФИКС: Упрощенная версия prepare_database
@pytest.fixture(scope="function", autouse=True)
async def prepare_database(event_loop):
    """Создает и очищает базу данных"""
    # Используем event_loop из фикстуры
    # Создаем таблицы
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

    # Удаляем таблицы после теста
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


# Фикстура для сессии БД
@pytest.fixture
async def db_session() -> AsyncSession:
    """Асинхронная сессия БД"""
    async with AsyncTestingSessionLocal() as session:
        yield session


# Фикстура для тестового клиента
@pytest.fixture
def client(db_session):
    """Тестовый клиент FastAPI"""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# Простые фикстуры для тестовых данных
@pytest.fixture
async def test_user(db_session):
    """Создает тестового пользователя"""
    from app.db.models import User  # Локальный импорт

    user = User(
        email="test@example.com",
        password_hash=hash_password("testpassword123"),
        role="applicant",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def test_status(db_session):
    """Создает тестовый статус"""
    from app.db.models import Status  # Локальный импорт

    status = Status(name="draft", description="Черновик заявления")
    db_session.add(status)
    await db_session.commit()
    await db_session.refresh(status)
    return status


@pytest.fixture
async def test_program(db_session):
    """Создает тестовую программу"""
    from app.db.models import EducationalProgram  # Локальный импорт

    program = EducationalProgram(
        code="CS101",
        name="Computer Science",
        faculty="Информационные технологии",
        study_form="full_time",
        available_places=25
    )
    db_session.add(program)
    await db_session.commit()
    await db_session.refresh(program)
    return program