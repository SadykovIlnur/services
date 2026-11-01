from fastapi import APIRouter

from app.dependencies import DataServiceClientDep, KafkaProducerDep
from app.schemas.scoring import RepeaterScoringRequest, ScoringResponse
from app.scoring.services import repeater_scoring_process


router = APIRouter(prefix="/scoring", tags=["Scoring"])


@router.post("/repeater", response_model=ScoringResponse)
async def post_repeater(
    request: RepeaterScoringRequest,
    data_service_client: DataServiceClientDep,
    kafka_producer: KafkaProducerDep,
) -> ScoringResponse:
    """
    Возвращает решение по скорингу на основе данных пользователя и
    списка продуктов и один продукт при одобрении.
    Обновляет историю клиента в data-service через
    "event": "repeater_accepted" в Kafka.
    Для клиента - repeater.
    """
    return await repeater_scoring_process(
        request, data_service_client, kafka_producer
    )
