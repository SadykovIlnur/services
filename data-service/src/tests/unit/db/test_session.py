from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.db.session import DBDependency


class TestDBDependency:
    """Корректная работа класса DBDependency."""

    def test_session_factory_drop_before_init(self) -> None:
        """До init() доступ к session_factory падает с RuntimeError."""
        dependency = DBDependency()

        with pytest.raises(RuntimeError):
            _ = dependency.session_factory

    def test_engine_drop_before_init(self) -> None:
        """До init() доступ к engine падает с RuntimeError."""
        dependency = DBDependency()

        with pytest.raises(RuntimeError):
            _ = dependency.engine

    def test_init_creates_engine_and_factory(self) -> None:
        """init() создаёт движок и фабрику сессий."""
        dependency = DBDependency()
        fake_engine = MagicMock()
        fake_factory = MagicMock()

        with patch(
            "app.db.session.create_async_engine", return_value=fake_engine
        ) as create_engine_mock, patch(
            "app.db.session.async_sessionmaker", return_value=fake_factory
        ):
            dependency.init()

        create_engine_mock.assert_called_once()

        assert dependency.engine is fake_engine
        assert dependency.session_factory is fake_factory

    def test_init_is_idempotent(self) -> None:
        """Повторный init() не пересоздаёт движок."""
        dependency = DBDependency()
        fake_engine = MagicMock()

        with patch(
            "app.db.session.create_async_engine", return_value=fake_engine
        ) as create_engine_mock, patch(
            "app.db.session.async_sessionmaker", return_value=MagicMock()
        ):
            dependency.init()
            dependency.init()

        assert create_engine_mock.call_count == 1

    async def test_close_disposes_engine_and_resets_state(self) -> None:
        """close() освобождает движок и сбрасывает состояние."""
        dependency = DBDependency()
        fake_engine = MagicMock()
        fake_engine.dispose = AsyncMock()

        with patch(
            "app.db.session.create_async_engine", return_value=fake_engine
        ), patch(
            "app.db.session.async_sessionmaker", return_value=MagicMock()
        ):
            dependency.init()

        await dependency.close()

        fake_engine.dispose.assert_awaited_once()
        with pytest.raises(RuntimeError):
            _ = dependency.engine
        with pytest.raises(RuntimeError):
            _ = dependency.session_factory

    async def test_close_when_not_initialized(self) -> None:
        """close() без init() не падает."""
        dependency = DBDependency()

        await dependency.close()
