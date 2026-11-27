from fastapi import APIRouter

from app.dependencies import AntifraudServiceClientDep, KafkaProducerDep
from app.schemas.scoring import PioneerScoringRequest, ScoringResponse
from app.scoring.services import pioneer_scoring_process


router = APIRouter(prefix="/scoring", tags=["Scoring"])


@router.post("/pioneer", response_model=ScoringResponse)
async def post_pioneer(
    request: PioneerScoringRequest,
    kafka_producer: KafkaProducerDep,
    antifraud_service_client: AntifraudServiceClientDep,
) -> ScoringResponse:
    """
    Возвращает решение по скорингу
    на основе антифрод-проверки, данных пользователя и списка продуктов
    и один продукт при одобрении.
    Сохраняет профиль клиента и одобренный продукт в data-service через
    "event": "pioneer_accepted" в Kafka.
    Для клиента - pioneer.
    """
    return await pioneer_scoring_process(
        request, kafka_producer, antifraud_service_client
    )
