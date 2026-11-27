from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.api.v1 import pioneer_antifrauding, repeater_antifrauding
from app.clients.data_service import DataServiceClient
from app.clients.redis_client import RedisClient
from app.config.config import load_config


api_router = APIRouter(prefix="/api/antifraud")
api_router.include_router(pioneer_antifrauding.router)
api_router.include_router(repeater_antifrauding.router)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Загружает конфиг, создаёт HTTP-клиент data-service, кэш Redis,
    кладёт их в app.state для DI.
    """
    config = load_config()
    data_service_client = DataServiceClient(config.data_service)
    redis_client = RedisClient(config.redis)
    app.state.config = config
    app.state.data_service_client = data_service_client
    app.state.redis_client = redis_client
    try:
        yield
    finally:
        await data_service_client.close()
        await redis_client.close()


app = FastAPI(
    title="Antifraud service",
    docs_url="/antifrauding/docs",
    redoc_url="/antifrauding/redoc",
    openapi_url="/antifrauding/openapi.json",
    lifespan=lifespan,
)

app.include_router(api_router)


@app.get("/antifrauding/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
