from typing import Any

import httpx

from app.clients.data_service import DataServiceClient
from tests.constants import PHONE
from tests.helpers import data_service_config, make_profile
from tests.mocks import DataServiceMock


def make_client(
    mock: DataServiceMock,
    *,
    max_attempts: int = 2,
) -> DataServiceClient:
    """Создаёт DataServiceClient, направленный в data_service_mock."""
    config = data_service_config()
    transport = httpx.MockTransport(mock.handle)
    return DataServiceClient(config, transport=transport)


def seed_user(
    mock: DataServiceMock,
    phone: str = PHONE,
    **profile_overrides: Any,
) -> None:
    """Сохраняет в мок клиента с дефолтным профилем и пустой историей."""
    mock.seed(
        phone,
        profile=make_profile(**profile_overrides),
        history=[],
    )
