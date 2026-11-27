from typing import Annotated, cast

from fastapi import Depends, Request

from app.clients.antifraud_service import AntifraudServiceClient
from app.clients.data_service import DataServiceClient
from app.clients.kafka_producer import KafkaProducerClient


def get_antifraud_service_client(request: Request) -> AntifraudServiceClient:
    """DI-провайдер HTTP-клиента antifraud-service."""
    return cast(
        AntifraudServiceClient, request.app.state.antifraud_service_client
    )


def get_data_service_client(request: Request) -> DataServiceClient:
    """DI-провайдер HTTP-клиента data-service."""
    return cast(DataServiceClient, request.app.state.data_service_client)


def get_kafka_producer_client(request: Request) -> KafkaProducerClient:
    """DI-провайдер Kafka-producer."""
    return cast(KafkaProducerClient, request.app.state.kafka_producer)


AntifraudServiceClientDep = Annotated[
    AntifraudServiceClient, Depends(get_antifraud_service_client)
]

DataServiceClientDep = Annotated[
    DataServiceClient, Depends(get_data_service_client)
]

KafkaProducerDep = Annotated[
    KafkaProducerClient, Depends(get_kafka_producer_client)
]
