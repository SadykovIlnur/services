from typing import Any, cast

from fastapi import HTTPException, status
from fastapi.encoders import jsonable_encoder
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import UPDATE_LOAN_FIELDS
from app.models.employment_type import EmploymentType
from app.models.loan import Loan
from app.models.loan_status import LoanStatus
from app.models.product import Product
from app.models.profile import Profile as ProfileModel
from app.schemas.loan_history import LoanHistory, LoanRequestData
from app.schemas.profile import Profile
from app.services.mappers import date_to_datetime, loan_history_model_to_schema


async def _get_id_by_name(
    session: AsyncSession, model: type[Any], name: str
) -> int:
    """Возвращает id записи по её name."""
    result = await session.execute(select(model.id).where(model.name == name))
    return cast(int, result.scalar_one())


async def _get_product_id(session: AsyncSession, name: str) -> int:
    """Возвращает id продукта по его name."""
    result = await session.execute(
        select(Product.id).where(Product.name == name)
    )
    product_id = result.scalar_one_or_none()
    if product_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Неизвестный продукт: {name!r}.",
        )
    return product_id


async def _load_loan(session: AsyncSession, loan_id: str) -> Loan | None:
    """Выгружает ORM-модель займа по её id."""
    result = await session.execute(select(Loan).where(Loan.loan_id == loan_id))
    return result.scalar_one_or_none()


async def _add_loan(
    session: AsyncSession,
    phone: str,
    record: LoanHistory,
) -> None:
    """Добавляет новую запись займа."""
    session.add(
        Loan(
            loan_id=record.loan_id,
            product_id=await _get_product_id(session, record.product_name),
            amount=record.amount,
            issue_date=date_to_datetime(record.issue_date),
            term_days=record.term_days,
            status_id=await _get_id_by_name(
                session, LoanStatus, record.status
            ),
            close_date=(
                date_to_datetime(record.close_date)
                if record.close_date is not None
                else None
            ),
            phone=phone,
        )
    )


async def add_loan_from_kafka_message(
    session: AsyncSession,
    phone: str,
    loan_entry: LoanHistory,
) -> bool:
    """
    Идемпотентно добавляет запись займа.
    - если loan_id уже есть — ничего не делает, False;
    - иначе добавляет запись, True.
    """
    existing_loan = await _load_loan(session, loan_entry.loan_id)
    if existing_loan is not None:
        return False
    await _add_loan(session, phone, loan_entry)
    return True


async def update_profile(
    session: AsyncSession,
    phone: str,
    profile_model: ProfileModel | None,
    profile: Profile,
) -> bool:
    """
    Создаёт/обновляет профиль. Возвращает bool-значение:
    True — если клиент создан, False — если обновлён.
    """
    employment_type_id = await _get_id_by_name(
        session, EmploymentType, profile.employment_type
    )
    if profile_model is None:
        profile_model = ProfileModel(
            phone=phone,
            age=profile.age,
            monthly_income=profile.monthly_income,
            employment_type_id=employment_type_id,
            has_property=profile.has_property,
        )
        session.add(profile_model)
        return True

    profile_model.age = profile.age
    profile_model.monthly_income = profile.monthly_income
    profile_model.employment_type_id = employment_type_id
    profile_model.has_property = profile.has_property
    return False


def _merge_loan_fields(
    existing_loan: Loan, new_fields_data: dict[str, Any]
) -> LoanHistory:
    """Объединяет текущие поля займа с новыми и валидирует результат."""
    current_record = loan_history_model_to_schema(existing_loan)
    try:
        return LoanHistory.model_validate(
            {**current_record.model_dump(), **new_fields_data}
        )
    except ValidationError as exception:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=jsonable_encoder(exception.errors()),
        ) from exception


async def update_loan_entry(
    session: AsyncSession,
    phone: str,
    loan_entry: LoanRequestData,
    *,
    existing_loan: Loan | None,
) -> None:
    """Создаёт/обновляет запись займа."""
    if existing_loan is None:
        new_record = LoanHistory.model_validate(loan_entry.model_dump())
        await _add_loan(session, phone, new_record)
        return

    new_fields_data = loan_entry.model_dump(
        exclude_unset=True, exclude={"loan_id"}
    )
    if not new_fields_data:
        return

    merged_record = _merge_loan_fields(existing_loan, new_fields_data)
    existing_loan.status_id = await _get_id_by_name(
        session, LoanStatus, merged_record.status
    )
    existing_loan.close_date = (
        date_to_datetime(merged_record.close_date)
        if merged_record.close_date is not None
        else None
    )


def _validate_update_fields(new_fields_data: dict[str, Any]) -> None:
    """
    Проверяет, что при обновлении кредитной записи изменяются
    только поля status и close_date.
    """
    forbidden_fields = set(new_fields_data) - UPDATE_LOAN_FIELDS
    if forbidden_fields:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=("Разрешено изменять только поля status и close_date"),
        )


async def validate_loan_entry(
    session: AsyncSession, loan_entry: LoanRequestData
) -> Loan | None:
    """
    Проверяет loan_entry до записи в БД.
    - для нового loan_id — полная валидация LoanHistory;
    - для существующего — валидация разрешённых полей.
    """
    existing_loan = await _load_loan(session, loan_entry.loan_id)
    if existing_loan is None:
        try:
            LoanHistory.model_validate(loan_entry.model_dump())
        except ValidationError as exception:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=jsonable_encoder(exception.errors()),
            ) from exception
        return None

    new_fields_data = loan_entry.model_dump(
        exclude_unset=True, exclude={"loan_id"}
    )
    if not new_fields_data:
        return existing_loan

    _validate_update_fields(new_fields_data)
    _merge_loan_fields(existing_loan, new_fields_data)
    return existing_loan
