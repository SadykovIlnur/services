from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.api.v1 import debug, get_user_data, put_user_data
from app.clients.kafka_consumer import KafkaConsumerClient
from app.config.config import load_config
from app.db.session import db_dependency
from app.storage.in_memory_storage import in_memory_storage
from app.storage.initial_test_datas import init_test_storage


data_service_router = APIRouter(prefix="")
data_service_router.include_router(get_user_data.router)
data_service_router.include_router(put_user_data.router)
data_service_router.include_router(debug.router)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Загружает конфиг, заполняет локальное хранилище тестовыми данными,
    создаёт Kafka-consumer.
    """
    config = load_config()
    await init_test_storage(in_memory_storage)
    kafka_consumer = KafkaConsumerClient(config.kafka, in_memory_storage)
    try:
        await kafka_consumer.start()
    except Exception:
        await kafka_consumer.stop()
        raise
    app.state.config = config
    app.state.kafka_consumer = kafka_consumer
    try:
        yield
    finally:
        await kafka_consumer.stop()
        await db_dependency.close()


app = FastAPI(
    title="Data service",
    docs_url="/data-service/docs",
    redoc_url="/data-service/redoc",
    openapi_url="/data-service/openapi.json",
    lifespan=lifespan,
)
app.include_router(data_service_router)


@app.get("/data-service/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
