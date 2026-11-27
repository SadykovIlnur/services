from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.api.v1 import pioneer_scoring, repeater_scoring
from app.clients.antifraud_service import AntifraudServiceClient
from app.clients.data_service import DataServiceClient
from app.clients.kafka_producer import KafkaProducerClient
from app.config.config import load_config
from app.observability.metrics import setup_metrics
from app.observability.tracing import setup_tracing


scoring_router = APIRouter(prefix="/api")
scoring_router.include_router(pioneer_scoring.router)
scoring_router.include_router(repeater_scoring.router)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Загружает конфиг, создаёт HTTP-клиент data-service, antifraud-service и
    Kafka-producer, кладёт их в app.state для DI.
    """
    config = load_config()
    data_service_client = DataServiceClient(config.data_service)
    antifraud_service_client = AntifraudServiceClient(config.antifraud_service)
    kafka_producer = KafkaProducerClient(config.kafka)
    try:
        await kafka_producer.start()
    except Exception:
        await kafka_producer.stop()
        raise
    app.state.config = config
    app.state.antifraud_service_client = antifraud_service_client
    app.state.data_service_client = data_service_client
    app.state.kafka_producer = kafka_producer
    try:
        yield
    finally:
        await antifraud_service_client.close()
        await data_service_client.close()
        await kafka_producer.stop()
        app.state.trace_provider.shutdown()


app = FastAPI(
    title="Scoring service",
    docs_url="/scoring/docs",
    redoc_url="/scoring/redoc",
    openapi_url="/scoring/openapi.json",
    lifespan=lifespan,
)

app.state.trace_provider = setup_tracing(app)
setup_metrics(app)

app.include_router(scoring_router)


@app.get("/scoring/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
