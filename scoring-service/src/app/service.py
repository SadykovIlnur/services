from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.api.v1 import scoring
from app.storage.in_memory_storage import in_memory_storage
from app.storage.initial_test_datas import init_test_storage


scoring_router = APIRouter(prefix="/api")
scoring_router.include_router(scoring.router)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Заполнение локального хранилища тестовыми данными."""
    await init_test_storage(in_memory_storage)
    yield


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
