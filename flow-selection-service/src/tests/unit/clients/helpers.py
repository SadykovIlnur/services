from collections.abc import Callable

import httpx

from app.clients.data_service import DataServiceClient
from app.config.config import DataServiceConfig

Handler = Callable[[httpx.Request], httpx.Response]


def make_client(
    config: DataServiceConfig, handler: Handler
) -> DataServiceClient:
    """Формирует готовый DataServiceClient с подменённым транспортом."""
    return DataServiceClient(
        config, transport=httpx.MockTransport(handler)
    )
