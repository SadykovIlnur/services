from typing import Annotated, cast

from fastapi import Depends, Request

from app.clients.data_service import DataServiceClient
from app.clients.redis_client import RedisClient


def get_data_service_client(request: Request) -> DataServiceClient:
    """DI-провайдер HTTP-клиента data-service."""
    return cast(DataServiceClient, request.app.state.data_service_client)


def get_redis_client(request: Request) -> RedisClient:
    """DI-провайдер Redis-клиента."""
    return cast(RedisClient, request.app.state.redis_client)


DataServiceClientDep = Annotated[
    DataServiceClient, Depends(get_data_service_client)
]


RedisClientDep = Annotated[RedisClient, Depends(get_redis_client)]
