import os

from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
    OTLPSpanExporter,
)
from opentelemetry.instrumentation.aiokafka import AIOKafkaInstrumentor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from sqlalchemy.ext.asyncio import AsyncEngine

from app.constants import DEFAULT_OTLP_ENDPOINT, SERVICE_NAME


def _build_resource() -> Resource:
    """Формирует Resource с идентификацией сервиса и окружения."""
    return Resource.create(
        {
            "service.name": os.getenv("OTEL_SERVICE_NAME", SERVICE_NAME),
            "service.version": os.getenv("APP_VERSION", "0.1.0"),
            "deployment.environment": os.getenv("APP_ENV", "prod"),
        }
    )


def _build_tracer_provider(resource: Resource) -> TracerProvider:
    """Создаёт TracerProvider с OTLP gRPC-экспортёром."""
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", DEFAULT_OTLP_ENDPOINT)
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint, insecure=True))
    )
    return provider


def setup_tracing(app: FastAPI) -> TracerProvider:
    """
    Настраивает OTLP-экспорт трейсов в otel-collector и автоинструментацию.
    """
    provider = _build_tracer_provider(_build_resource())
    trace.set_tracer_provider(provider)

    FastAPIInstrumentor.instrument_app(app)
    AIOKafkaInstrumentor().instrument()
    return provider


def setup_sqlalchemy_tracing(engine: AsyncEngine) -> None:
    """
    Инструментирует конкретный SQLAlchemy engine.
    Вызывается внутри lifespan, после создания engine.
    """
    SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine)
