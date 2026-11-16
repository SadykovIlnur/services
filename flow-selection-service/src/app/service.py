from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.api.v1 import products
from app.clients.data_service import DataServiceClient
from app.clients.redis_client import RedisClient
from app.config.config import load_config
from app.observability.metrics import setup_metrics
from app.observability.tracing import setup_tracing


api_router = APIRouter(prefix="/api")
api_router.include_router(products.router)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Загружает конфиг, создаёт HTTP-клиент data-service, кэш Redis и
    кладёт их в app.state для DI через зависимости.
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
        app.state.trace_provider.shutdown()


app = FastAPI(
    title="Flow selection service",
    docs_url="/flow-selection/docs",
    redoc_url="/flow-selection/redoc",
    openapi_url="/flow-selection/openapi.json",
    lifespan=lifespan,
)

app.state.trace_provider = setup_tracing(app)
setup_metrics(app)

app.include_router(api_router)


@app.get("/flow-selection/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
