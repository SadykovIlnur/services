from fastapi import APIRouter

from app.antifraud.service import PioneerAntifraudService
from app.dependencies import RedisClientDep
from app.schemas.antifraud import AntifraudResponse, PioneerAntifraudRequest


router = APIRouter(prefix="/pioneer", tags=["Antifrauding"])


@router.post("/check", response_model=AntifraudResponse)
async def post_check_pioneer(
    request: PioneerAntifraudRequest,
    redis_client: RedisClientDep,
) -> AntifraudResponse:
    """
    Возвращает решение по антифрод-проверке на основе данных пользователя.
    Проверки: B1, B2, B3, P1, P2.
    Для клиента - pioneer.
    """
    return await PioneerAntifraudService(redis_client).process(request)
