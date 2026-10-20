from fastapi import APIRouter, FastAPI

from app.api.v1 import products


api_router = APIRouter(prefix="/api")
api_router.include_router(products.router)


app = FastAPI(
    title="Flow selection service",
    docs_url="/flow-selection/docs",
    redoc_url="/flow-selection/redoc",
    openapi_url="/flow-selection/openapi.json",
)
app.include_router(api_router)


@app.get("/flow-selection/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
