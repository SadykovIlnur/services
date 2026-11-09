from collections.abc import Callable
from contextlib import asynccontextmanager
from typing import Any
from unittest.mock import AsyncMock, MagicMock

from app.db.session import db_dependency


def make_seed_steps(
    calls: list[str],
    *,
    empty_db: bool = True,
) -> dict[str, Callable[..., Any]]:
    """Фабрика фейковых seed_data, пишущих в calls."""
    async def fake_empty_check(session) -> bool:
        calls.append("empty_check")
        return empty_db

    async def fake_seed_base(session, filename, model) -> None:
        calls.append(f"base:{filename}")

    async def fake_seed_products(session) -> None:
        calls.append("products")

    async def fake_seed_profiles(session) -> None:
        calls.append("profiles")

    async def fake_seed_loans(session) -> None:
        calls.append("loans")

    return {
        "_empty_db_check": fake_empty_check,
        "_seed_base": fake_seed_base,
        "_seed_products": fake_seed_products,
        "_seed_profiles": fake_seed_profiles,
        "_seed_loans": fake_seed_loans,
    }


def make_session_factory() -> tuple[AsyncMock, MagicMock]:
    """Возвращает (commit_mock, mock_factory) с in-memory session."""
    commit_mock = AsyncMock()
    mock_session = MagicMock()
    mock_session.commit = commit_mock

    @asynccontextmanager
    async def _session_cm():
        yield mock_session

    return commit_mock, MagicMock(side_effect=lambda: _session_cm())


def patch_session_factory(monkeypatch, mock_factory: MagicMock) -> None:
    """Подменяет _session_factory у db_dependency."""
    monkeypatch.setattr(
       db_dependency, "_session_factory", mock_factory
    )
