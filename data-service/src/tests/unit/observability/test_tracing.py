from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from unittest.mock import MagicMock, patch

from app.constants import DEFAULT_OTLP_ENDPOINT, SERVICE_NAME
from app.observability import tracing


def test_build_resource_uses_env(monkeypatch) -> None:
    """Формирование Resource с учётом переменных окружения."""
    monkeypatch.setenv("APP_VERSION", "1.2.3")
    monkeypatch.setenv("APP_ENV", "test")
    resource = object()

    with patch.object(
        Resource,
        "create",
        return_value=resource,
    ) as create:
        result = tracing._build_resource()

    assert result is resource
    create.assert_called_once_with(
        {
            "service.name": SERVICE_NAME,
            "service.version": "1.2.3",
            "deployment.environment": "test",
        }
    )


def test_build_resource_uses_defaults(monkeypatch) -> None:
    """Формирование Resource со значениями по умолчанию."""
    monkeypatch.delenv("APP_VERSION", raising=False)
    monkeypatch.delenv("APP_ENV", raising=False)
    resource = object()

    with patch.object(
        Resource,
        "create",
        return_value=resource,
    ) as create:
        result = tracing._build_resource()

    assert result is resource
    create.assert_called_once_with(
        {
            "service.name": SERVICE_NAME,
            "service.version": "0.1.0",
            "deployment.environment": "prod",
        }
    )


def test_build_tracer_provider_uses_env_endpoint(monkeypatch) -> None:
    """Создание TracerProvider с endpoint из окружения."""
    monkeypatch.setenv(
        "OTEL_EXPORTER_OTLP_ENDPOINT",
        "http://custom-collector:4317",
    )
    resource = MagicMock()
    provider = MagicMock()
    exporter = MagicMock()
    processor = MagicMock()

    with (
        patch.object(
            tracing,
            "TracerProvider",
            return_value=provider,
        ) as provider_cls,
        patch.object(
            tracing,
            "OTLPSpanExporter",
            return_value=exporter,
        ) as exporter_cls,
        patch.object(
            tracing,
            "BatchSpanProcessor",
            return_value=processor,
        ) as processor_cls,
    ):
        result = tracing._build_tracer_provider(resource)

    assert result is provider
    provider_cls.assert_called_once_with(resource=resource)
    exporter_cls.assert_called_once_with(
        endpoint="http://custom-collector:4317",
        insecure=True,
    )
    processor_cls.assert_called_once_with(exporter)
    provider.add_span_processor.assert_called_once_with(processor)


def test_build_tracer_provider_uses_default_endpoint(monkeypatch) -> None:
    """Создание TracerProvider с endpoint по умолчанию."""
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    resource = MagicMock()
    provider = MagicMock()
    exporter = MagicMock()
    processor = MagicMock()

    with (
        patch.object(
            tracing,
            "TracerProvider",
            return_value=provider,
        ),
        patch.object(
            tracing,
            "OTLPSpanExporter",
            return_value=exporter,
        ) as exporter_cls,
        patch.object(
            tracing,
            "BatchSpanProcessor",
            return_value=processor,
        ),
    ):
        tracing._build_tracer_provider(resource)

    exporter_cls.assert_called_once_with(
        endpoint=DEFAULT_OTLP_ENDPOINT,
        insecure=True,
    )


def test_setup_tracing() -> None:
    """Подключение OTel-трейсинга и автоинструментации."""
    app = MagicMock()
    resource = MagicMock()
    provider = MagicMock()
    aiokafka_instrumentor = MagicMock()

    with (
        patch.object(
            tracing,
            "_build_resource",
            return_value=resource,
        ) as build_resource,
        patch.object(
            tracing,
            "_build_tracer_provider",
            return_value=provider,
        ) as build_provider,
        patch.object(
            trace,
            "set_tracer_provider",
        ) as set_tracer_provider,
        patch.object(
            FastAPIInstrumentor,
            "instrument_app",
        ) as instrument_app,
        patch.object(
            tracing,
            "AIOKafkaInstrumentor",
            return_value=aiokafka_instrumentor,
        ) as aiokafka_instrumentor_cls,
    ):
        result = tracing.setup_tracing(app)

    assert result is provider
    build_resource.assert_called_once_with()
    build_provider.assert_called_once_with(resource)
    set_tracer_provider.assert_called_once_with(provider)
    instrument_app.assert_called_once_with(app)
    aiokafka_instrumentor_cls.assert_called_once_with()
    aiokafka_instrumentor.instrument.assert_called_once_with()


def test_setup_sqlalchemy_tracing_instruments_sync_engine() -> None:
    """Инструментирует sync_engine переданного AsyncEngine."""
    engine = MagicMock()
    sync_engine = MagicMock()
    engine.sync_engine = sync_engine
    instrumentor = MagicMock()

    with patch.object(
        tracing,
        "SQLAlchemyInstrumentor",
        return_value=instrumentor,
    ) as instrumentor_cls:
        tracing.setup_sqlalchemy_tracing(engine)

    instrumentor_cls.assert_called_once_with()
    instrumentor.instrument.assert_called_once_with(engine=sync_engine)


def test_setup_sqlalchemy_tracing_uses_engine_sync_engine() -> None:
    """В instrument передаётся engine.sync_engine."""
    engine = MagicMock()
    sync_engine = object()
    engine.sync_engine = sync_engine
    instrumentor = MagicMock()

    with patch.object(
        tracing,
        "SQLAlchemyInstrumentor",
        return_value=instrumentor,
    ):
        tracing.setup_sqlalchemy_tracing(engine)

    instrumentor.instrument.assert_called_once_with(engine=sync_engine)
