import asyncio

from fastapi import APIRouter

from app.constants import ACCEPTED
from app.schemas.credit_client import UserData
from app.schemas.scoring import ScoringRequest, ScoringResponse
from app.scoring.score_calculate import scoring


router = APIRouter(prefix="/scoring", tags=["Scoring"])
_credit_client_base: dict[str, UserData] = {}
_credit_client_lock = asyncio.Lock()


async def _save_credit_client_data(user_data: UserData) -> None:
    """Сохраняет профиль клиента по номеру телефона."""
    async with _credit_client_lock:
        _credit_client_base[user_data.phone] = user_data


@router.post("/pioneer", response_model=ScoringResponse)
async def pioneer_scoring(request: ScoringRequest) -> ScoringResponse:
    """
    Возвращает решение по скорингу на основе данных пользователя и
    списка продуктов и один продукт при одобрении. Сохраняет профиль клиента.
    """
    response = await scoring(request)
    if response.decision == ACCEPTED:
        await _save_credit_client_data(request.user_data)
    return response


@router.get("/_debug/clients", include_in_schema=False)
async def get_clients_base() -> dict[str, UserData]:
    """
    Возвращает список клиентов, сохраненных в памяти. Временный debug-endpoint.
    """
    return _credit_client_base
