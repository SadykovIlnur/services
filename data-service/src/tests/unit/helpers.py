from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock


def make_async_session_mock() -> MagicMock:
    """Мок AsyncSession."""
    session = MagicMock()
    session.get = AsyncMock()
    session.execute = AsyncMock()
    session.scalars = AsyncMock()
    session.commit = AsyncMock()
    session.add = MagicMock()

    @asynccontextmanager
    async def _begin():
        yield

    session.begin = MagicMock(side_effect=_begin)
    return session


def make_session_factory_mock(session: MagicMock) -> MagicMock:
    """Мок-фабрика сессий, возвращающая заданную сессию в async with."""
    @asynccontextmanager
    async def _cm():
        yield session

    return MagicMock(side_effect=lambda: _cm())
