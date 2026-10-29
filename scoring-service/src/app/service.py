from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.api.v1 import pioneer_scoring, repeater_scoring
from app.clients.data_service import DataServiceClient
from app.config.config import load_config


scoring_router = APIRouter(prefix="/api")
scoring_router.include_router(pioneer_scoring.router)
scoring_router.include_router(repeater_scoring.router)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Загружает конфиг, создаёт HTTP-клиент data-service и
    кладёт их в ``app.state`` для DI через зависимости.
    """
    config = load_config()
    data_service_client = DataServiceClient(config.data_service)
    app.state.config = config
    app.state.data_service_client = data_service_client
    try:
        yield
    finally:
        await data_service_client.close()


app = FastAPI(
    title="Scoring service",
    docs_url="/scoring/docs",
    redoc_url="/scoring/redoc",
    openapi_url="/scoring/openapi.json",
    lifespan=lifespan,
)
app.include_router(scoring_router)


@app.get("/scoring/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
