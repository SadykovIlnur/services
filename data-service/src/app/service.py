from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from app.api.v1 import debug, get_user_data, put_user_data
from app.storage.in_memory_storage import in_memory_storage
from app.storage.initial_test_datas import init_test_storage


data_service_router = APIRouter(prefix="")
data_service_router.include_router(get_user_data.router)
data_service_router.include_router(put_user_data.router)
data_service_router.include_router(debug.router)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Заполнение локального хранилища тестовыми данными."""
    await init_test_storage(in_memory_storage)
    yield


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
