from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.api.v1 import debug, get_user_data, products, put_user_data
from app.clients.kafka_consumer import KafkaConsumerClient
from app.config.config import load_config
from app.db.seed_data import seed_data
from app.db.session import db_dependency
from app.services.kafka_event_service import KafkaEventService


data_service_router = APIRouter(prefix="")
data_service_router.include_router(get_user_data.router)
data_service_router.include_router(put_user_data.router)
data_service_router.include_router(products.router)
data_service_router.include_router(debug.router)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Инициализирует движок БД, загружает конфиг,
    заполняет БД тестовыми данными, создаёт Kafka-consumer.
    """
    config = load_config()
    db_dependency.init()
    kafka_consumer = KafkaConsumerClient(
        config.kafka, KafkaEventService(db_dependency.session_factory)
    )
    try:
        await seed_data()
        await kafka_consumer.start()
        app.state.config = config
        app.state.kafka_consumer = kafka_consumer
        yield
    except Exception:
        await kafka_consumer.stop()
        await db_dependency.close()
        raise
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
