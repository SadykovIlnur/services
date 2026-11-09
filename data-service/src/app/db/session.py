from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config.settings import settings


class DBDependency:
    """Класс для управления жизненным циклом движка и фабрики сессий."""

    def __init__(self) -> None:
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None

    def init(self) -> None:
        """Создаёт движок и фабрику сессий."""
        if self._engine is not None:
            return
        self._engine = create_async_engine(
            url=settings.db_settings.async_db_url,
            echo=settings.db_settings.db_echo,
            pool_pre_ping=True,
        )
        self._session_factory = async_sessionmaker(
            bind=self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        """Создает асинхронные сессии базы данных."""
        if self._session_factory is None:
            raise RuntimeError("DBDependency не инициализирован.")
        return self._session_factory

    @property
    def engine(self) -> AsyncEngine:
        if self._engine is None:
            raise RuntimeError("DBDependency не инициализирован.")
        return self._engine

    async def close(self) -> None:
        if self._engine is not None:
            await self._engine.dispose()
        self._engine = None
        self._session_factory = None


db_dependency = DBDependency()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI-зависимость: открывает сессию и коммитит её при успехе."""
    async with db_dependency.session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
