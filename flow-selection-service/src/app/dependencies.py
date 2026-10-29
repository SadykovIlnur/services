from typing import Annotated, cast

from fastapi import Depends, Request

from app.clients.data_service import DataServiceClient


def get_data_service_client(request: Request) -> DataServiceClient:
    """DI-провайдер HTTP-клиента data-service."""
    return cast(DataServiceClient, request.app.state.data_service_client)


DataServiceClientDep = Annotated[
    DataServiceClient, Depends(get_data_service_client)
]
