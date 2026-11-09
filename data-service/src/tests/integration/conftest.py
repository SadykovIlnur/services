import asyncio
from collections.abc import AsyncGenerator, Awaitable, Callable, Generator
from pathlib import Path

from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine
)
from sqlalchemy.pool import NullPool

from app.config.settings import settings
from app.db.session import db_dependency
from app.db.seed_data import seed_data
from app.models.employment_type import EmploymentType
from app.models.loan import Loan
from app.models.loan_status import LoanStatus
from app.models.profile import Profile as ProfileModel
from app.schemas.loan_history import LoanHistory
from app.schemas.profile import Profile
from app.service import app
from app.services.kafka_event_service import KafkaEventService
from app.services.mappers import date_to_datetime
from app.services.profile_services import _get_id_by_name, _get_product_id
from tests.constants import TEST_DB_NAME


_TRUNCATE_TABLES = text(
    "TRUNCATE TABLE loans, profiles RESTART IDENTITY CASCADE"
)

_TRUNCATE_ALL_TABLES = text(
    "TRUNCATE TABLE loans, profiles, employment_types, "
    "loan_statuses, products RESTART IDENTITY CASCADE"
)

ALEMBIC_INI: Path = Path(__file__).resolve().parents[3] / "alembic.ini"


SeedRecord = tuple[str, Profile, list[LoanHistory]]


async def _create_test_database() -> None:
    """Создаёт изолированную тестовую БД, если её ещё нет."""
    base = settings.db_settings
    database_url = (
        f"postgresql+asyncpg://{base.db_user}:"
        f"{base.db_password.get_secret_value()}"
        f"@{base.db_host}:{base.db_port}/postgres"
    )
    engine = create_async_engine(database_url, isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as conn:
            exists = await conn.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": TEST_DB_NAME},
            )
            if not exists:
                await conn.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    finally:
        await engine.dispose()


def _upgrade_database_to_head() -> None:
    """применяет миграции для тестовой БД."""
    alembic_cfg = Config(str(ALEMBIC_INI))
    command.upgrade(alembic_cfg, "head")


@pytest.fixture(scope="session", autouse=True)
def _null_pool_engine() -> Generator[None, None, None]:
    """Заменяет engine/db_dependency на NullPool; наполняет БД данными."""
    settings.db_settings.db_name = TEST_DB_NAME
    asyncio.run(_create_test_database())
    _upgrade_database_to_head()
    engine = create_async_engine(
        url=settings.db_settings.async_db_url,
        echo=settings.db_settings.db_echo,
        poolclass=NullPool,
    )
    session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    db_dependency._engine = engine
    db_dependency._session_factory = session_factory
    asyncio.run(_reset_all_tables(engine))
    asyncio.run(seed_data())
    yield
    asyncio.run(engine.dispose())


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Асинхронный тестовый клиент (lifespan не запускается)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as async_client:
        yield async_client


async def _reset_database() -> None:
    """Очищает транзакционные таблицы."""
    async with db_dependency.session_factory() as session:
        await session.execute(_TRUNCATE_TABLES)
        await session.commit()


@pytest_asyncio.fixture(autouse=True)
async def reset_database() -> AsyncGenerator[None, None]:
    """Очищает транзакционные таблицы до и после каждого теста."""
    await _reset_database()
    yield
    await _reset_database()


async def _reset_all_tables(engine: AsyncEngine) -> None:
    """Полностью очищает тестовую БД."""
    async with engine.begin() as conn:
        await conn.execute(_TRUNCATE_ALL_TABLES)


async def _seed_async(records: list[SeedRecord]) -> None:
    async with db_dependency.session_factory() as session:
        for phone, profile, history in records:
            session.add(ProfileModel(
                phone=phone,
                age=profile.age,
                monthly_income=profile.monthly_income,
                employment_type_id=await _get_id_by_name(
                    session, EmploymentType, profile.employment_type
                ),
                has_property=profile.has_property,
            ))
            for loan in history:
                session.add(Loan(
                    loan_id=loan.loan_id,
                    product_id=await _get_product_id(
                        session, loan.product_name
                    ),
                    amount=loan.amount,
                    issue_date=date_to_datetime(loan.issue_date),
                    term_days=loan.term_days,
                    status_id=await _get_id_by_name(
                        session, LoanStatus, loan.status
                    ),
                    close_date=(
                        date_to_datetime(loan.close_date)
                        if loan.close_date is not None else None
                    ),
                    phone=phone,
                ))
        await session.commit()


@pytest_asyncio.fixture
async def seed_storage() -> Callable[[list[SeedRecord]], Awaitable[None]]:
    async def _seed(records: list[SeedRecord]) -> None:
        await _seed_async(records)
    return _seed


@pytest.fixture
def kafka_event_service() -> KafkaEventService:
    """Сервис событий с актуальной фабрикой."""
    return KafkaEventService(db_dependency.session_factory)
