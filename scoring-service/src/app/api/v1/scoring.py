from typing import Any

from fastapi import APIRouter, HTTPException, status

from app.constants import ACCEPTED
from app.schemas.scoring import (
    PioneerScoringRequest,
    RepeaterScoringRequest,
    ScoringResponse,
)
from app.scoring.score_calculate import pioneer_scoring, repeater_scoring
from app.storage.in_memory_storage import (
    build_history_record,
    in_memory_storage,
)


router = APIRouter(prefix="/scoring", tags=["Scoring"])


@router.post("/pioneer", response_model=ScoringResponse)
async def post_pioneer(request: PioneerScoringRequest) -> ScoringResponse:
    """
    Возвращает решение по скорингу на основе данных пользователя и
    списка продуктов и один продукт при одобрении.
    Сохраняет профиль клиента и одобренный продукт.
    Для клиента - pioneer.
    """
    response = await pioneer_scoring(request.user_data, request.products)
    if response.decision == ACCEPTED and response.product is not None:
        await in_memory_storage.save_or_update_client(request.user_data)
        await in_memory_storage.add_history(
            request.user_data.phone,
            build_history_record(response.product),
        )
    return response


@router.post("/repeater", response_model=ScoringResponse)
async def post_repeater(request: RepeaterScoringRequest) -> ScoringResponse:
    """
    Возвращает решение по скорингу на основе данных пользователя и
    списка продуктов и один продукт при одобрении. Обновляет профиль клиента.
    Для клиента - repeater.
    """
    credit_client = await in_memory_storage.get_client(request.phone)
    if credit_client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="""Такого клиента не существует.""",
        )

    response = await repeater_scoring(
        credit_client.user_data, credit_client.credit_history, request.products
    )
    if response.decision == ACCEPTED and response.product is not None:
        await in_memory_storage.add_history(
            request.phone,
            build_history_record(response.product),
        )
    return response


@router.get("/_debug/clients", include_in_schema=False)
async def get_clients_base() -> dict[str, Any]:
    """
    Возвращает список клиентов с кредитной историей, сохраненных в памяти.
    Временный debug-endpoint.
    """
    clients = await in_memory_storage.get_all_clients()
    return {
        phone: {
            "user_data": user_data.user_data.model_dump(),
            "credit_history": [
                record.model_dump() for record in user_data.credit_history
            ],
        }
        for phone, user_data in clients.items()
    }
