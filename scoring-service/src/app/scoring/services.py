from datetime import UTC, datetime
import logging

from fastapi import HTTPException, status

from app.clients.data_service import DataServiceClient
from app.constants import (
    ACCEPTED,
    LOAN_ID_TIMESTAMP_FORMAT,
    OPEN,
    PIONEER,
    REPEATER,
    USER_DATA_ENDPOINT,
)
from app.exceptions.data_service_exceptions import DataServiceError
from app.schemas.credit_client import DataServiceProfile, UserData
from app.schemas.credit_history import CreditHistory
from app.schemas.data_service import UserDataRequest, UserDataResponse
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


async def _receive_credit_client(
    data_service_client: DataServiceClient,
    phone: str,
) -> UserDataResponse:
    """Получает данные клиента из data-service."""
    try:
        credit_client = await data_service_client.get_user_data(phone)
    except DataServiceError as exc:
        logger.exception(
            "Не удалось получить данные клиента (phone=%s, endpoint=GET %s)",
            phone,
            USER_DATA_ENDPOINT,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Сервис данных недоступен.",
        ) from exc

    if credit_client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Такого клиента не существует.",
        )
    return credit_client


async def _save_user_data(
    data_service_client: DataServiceClient,
    request_data: UserDataRequest,
    client_type: str,
) -> None:
    """Сохраняет данные клиента в data-service."""
    try:
        await data_service_client.put_user_data(request_data)
    except DataServiceError as exc:
        logger.exception(
            "Не удалось сохранить данные %s-клиента: "
            "phone=%s endpoint=PUT %s error=%s",
            client_type,
            request_data.phone,
            USER_DATA_ENDPOINT,
            exc,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Не удалось сохранить данные клиента.",
        ) from exc


async def pioneer_scoring_process(
    request: PioneerScoringRequest,
    data_service_client: DataServiceClient,
) -> ScoringResponse:
    """
    Возвращает решение по скорингу на основе данных пользователя и
    списка продуктов и один продукт при одобрении.
    Сохраняет профиль клиента и одобренный продукт
    в data-service через PUT-запрос.
    Для клиента - pioneer.
    """
    response = await pioneer_scoring(request.user_data, request.products)
    if response.decision == ACCEPTED and response.product is not None:
        phone = request.user_data.phone
        request_data = UserDataRequest(
            phone=phone,
            profile=DataServiceProfile.model_validate(
                request.user_data.model_dump(exclude={"phone"})
            ),
            loan_entry=_build_history_record(phone, response.product),
        )
        await _save_user_data(
            data_service_client, request_data, client_type=PIONEER
        )
    return response


async def repeater_scoring_process(
    request: RepeaterScoringRequest,
    data_service_client: DataServiceClient,
) -> ScoringResponse:
    """
    Возвращает решение по скорингу на основе данных пользователя и
    списка продуктов и один продукт при одобрении.
    Обновляет историю клиента в data-service через PUT-запрос.
    Для клиента - repeater.
    """
    credit_client = await _receive_credit_client(
        data_service_client, request.phone
    )
    repeater_user_data = UserData(
        phone=credit_client.phone, **credit_client.profile.model_dump()
    )
    response = await repeater_scoring(
        repeater_user_data, credit_client.history, request.products
    )
    if response.decision == ACCEPTED and response.product is not None:
        request_data = UserDataRequest(
            phone=request.phone,
            loan_entry=_build_history_record(request.phone, response.product),
        )
        await _save_user_data(
            data_service_client, request_data, client_type=REPEATER
        )
    return response
