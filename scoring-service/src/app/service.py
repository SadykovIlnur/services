from fastapi import APIRouter, FastAPI

from app.api.v1 import scoring


scoring_router = APIRouter(prefix="/api")
scoring_router.include_router(scoring.router)


app = FastAPI(
    title="Scoring service",
    docs_url="/scoring/docs",
    redoc_url="/scoring/redoc",
    openapi_url="/scoring/openapi.json",
)
app.include_router(scoring_router)


@app.get("/scoring/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
