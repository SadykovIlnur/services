from fastapi import APIRouter

from app.antifraud.service import RepeaterAntifraudService
from app.dependencies import DataServiceClientDep
from app.schemas.antifraud import AntifraudResponse, RepeaterAntifraudRequest


router = APIRouter(prefix="/repeater", tags=["Antifrauding"])


@router.post("/check", response_model=AntifraudResponse)
async def post_check_repeater(
    request: RepeaterAntifraudRequest,
    data_service_client: DataServiceClientDep,
) -> AntifraudResponse:
    """
    Возвращает решение по антифрод-проверке на основе данных пользователя.
    Проверки: B1, B2, B3, R1, R2.
    Для клиента - repeater.
    """
    return await RepeaterAntifraudService(data_service_client).process(request)
