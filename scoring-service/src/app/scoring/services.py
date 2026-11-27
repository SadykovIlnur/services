from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
import logging

from fastapi import HTTPException, status

from app.clients.antifraud_service import AntifraudServiceClient
from app.clients.data_service import DataServiceClient
from app.constants import (
    ACCEPTED,
    ANTIFRAUD_PASSED,
    KAFKA_MESSAGE_VERSION,
    LOAN_ID_TIMESTAMP_FORMAT,
    OPEN,
    PIONEER,
    PIONEER_ACCEPTED,
    REJECTED,
    REPEATER,
    REPEATER_ACCEPTED,
    USER_DATA_ENDPOINT,
    EventType,
)
from app.dependencies import KafkaProducerDep
from app.exceptions.antifraud_service_exceptions import AntifraudServiceError
from app.exceptions.data_service_exceptions import DataServiceError
from app.schemas.antifraud_service import AntifraudResponse
from app.schemas.credit_client import DataServiceProfile
from app.schemas.credit_history import CreditHistory
from app.schemas.data_service import UserDataResponse
from app.schemas.kafka_message import KafkaMessage
from app.schemas.product import CreditProduct
from app.schemas.scoring import (
    PioneerScoringRequest,
    RepeaterScoringRequest,
    ScoringResponse,
)
from app.scoring.score_calculate import pioneer_scoring, repeater_scoring


logger = logging.getLogger(__name__)


def _generate_loan_id(phone: str) -> str:
    """Генерирует loan_id формата loan_{phone}_{timestamp}."""
    timestamp = datetime.now(tz=UTC).strftime(LOAN_ID_TIMESTAMP_FORMAT)
    return f"loan_{phone}_{timestamp}"


def _build_history_record(
    phone: str, credit_product: CreditProduct
) -> CreditHistory:
    """Формирует запись кредитной истории по одобренному продукту."""
    return CreditHistory(
        loan_id=_generate_loan_id(phone),
        product_name=credit_product.name,
        amount=credit_product.max_amount,
        issue_date=datetime.now(tz=UTC).date(),
        term_days=credit_product.term_days,
        status=OPEN,
        close_date=None,
    )


def _build_kafka_message(
    *,
    phone: str,
    event: EventType,
    product: CreditProduct,
    profile: DataServiceProfile | None = None,
) -> KafkaMessage:
    """Формирует сообщение в Kafka."""
    return KafkaMessage(
        version=KAFKA_MESSAGE_VERSION,
        occurred_at=datetime.now(tz=UTC),
        phone=phone,
        event=event,
        profile=profile,
        history_entry=_build_history_record(phone, product),
    )


async def _receive_credit_client(
    data_service_client: DataServiceClient,
    phone: str,
) -> UserDataResponse:
    """Получает данные клиента из data-service."""
    try:
        credit_client = await data_service_client.get_user_data(phone)
    except DataServiceError as exception:
        logger.exception(
            "Не удалось получить данные клиента (phone=%s, endpoint=GET %s)",
            phone,
            USER_DATA_ENDPOINT,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Сервис данных недоступен.",
        ) from exception

    if credit_client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Такого клиента не существует.",
        )
    return credit_client


async def _antifraud_check(
    *,
    phone: str,
    flow_type: str,
    request: Callable[[], Awaitable[AntifraudResponse]],
) -> bool:
    """
    Выполняет антифрод-проверку. Возвращает True, если проверка пройдена.
    """
    try:
        antifraud_response = await request()
    except AntifraudServiceError as exception:
        logger.exception(
            "Не удалось выполнить антифрод-проверку (%s-клиента, phone=%s)",
            flow_type,
            phone,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Сервис антифрод недоступен.",
        ) from exception
    return antifraud_response.decision == ANTIFRAUD_PASSED


async def pioneer_scoring_process(
    request: PioneerScoringRequest,
    kafka_producer: KafkaProducerDep,
    antifraud_service_client: AntifraudServiceClient,
) -> ScoringResponse:
    """
    Выполняет антифрод-проверку, скоринг. Возвращает решение по скорингу
    на основе данных пользователя и списка продуктов
    и один продукт при одобрении.
    Сохраняет профиль клиента и одобренный продукт в data-service через
    "event": "pioneer_accepted" в Kafka.
    Для клиента - pioneer.
    """
    phone = request.user_data.phone
    is_antifraud_check_passed = await _antifraud_check(
        phone=phone,
        flow_type=PIONEER,
        request=lambda: antifraud_service_client.check_pioneer(
            request.user_data
        ),
    )
    if not is_antifraud_check_passed:
        return ScoringResponse(decision=REJECTED, product=None)

    response = await pioneer_scoring(request.user_data, request.products)
    if response.decision == ACCEPTED and response.product is not None:
        profile = DataServiceProfile.model_validate(
            request.user_data.model_dump(exclude={"phone"})
        )
        message = _build_kafka_message(
            phone=phone,
            event=PIONEER_ACCEPTED,
            profile=profile,
            product=response.product,
        )
        await kafka_producer.send(phone, message)
    return response


async def repeater_scoring_process(
    request: RepeaterScoringRequest,
    data_service_client: DataServiceClient,
    kafka_producer: KafkaProducerDep,
    antifraud_service_client: AntifraudServiceClient,
) -> ScoringResponse:
    """
    Выполняет антифрод-проверку, скоринг. Возвращает решение по скорингу
    на основе данных пользователя и списка продуктов
    и один продукт при одобрении.
    Обновляет историю клиента в data-service через
    "event": "repeater_accepted" в Kafka.
    Для клиента - repeater.
    """
    phone = request.user_data.phone
    current_profile = DataServiceProfile.model_validate(
        request.user_data.model_dump(exclude={"phone"})
    )

    is_antifraud_check_passed = await _antifraud_check(
        phone=phone,
        flow_type=REPEATER,
        request=lambda: antifraud_service_client.check_repeater(
            phone, current_profile
        ),
    )
    if not is_antifraud_check_passed:
        return ScoringResponse(decision=REJECTED, product=None)

    credit_client = await _receive_credit_client(data_service_client, phone)
    response = await repeater_scoring(
        request.user_data, credit_client.history, request.products
    )
    if response.decision == ACCEPTED and response.product is not None:
        message = _build_kafka_message(
            phone=phone,
            event=REPEATER_ACCEPTED,
            product=response.product,
        )
        await kafka_producer.send(phone, message)
    return response
