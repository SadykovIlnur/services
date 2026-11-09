from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import DBDependency, db_dependency
from app.models.loan import Loan
from app.models.profile import Profile as ProfileModel
from app.schemas.loan_history import LoanRequestData
from app.schemas.profile import Profile
from app.services.mappers import ProfileStorage, make_profile_schema
from app.services.profile_services import (
    update_loan_entry,
    update_profile,
    validate_loan_entry,
)


class DBStorage:
    """
    Асинхронное хранилище данных профилей клиентов и кредитных историй
    в PostgreSQL.
    """

    def __init__(self, db: DBDependency) -> None:
        self._db = db

    def _eager_options(self) -> tuple[Any, ...]:
        """Опции жадной загрузки связанных сущностей."""
        return (
            selectinload(ProfileModel.employment_type),
            selectinload(ProfileModel.loans).selectinload(Loan.product),
            selectinload(ProfileModel.loans).selectinload(Loan.status),
        )

    async def get_profile(self, phone: str) -> ProfileStorage:
        """
        Возвращает профиль клиента по номеру телефона.
        Или ошибку 404, если клиента нет.
        """
        async with self._db.session_factory() as session:
            profile = await session.execute(
                select(ProfileModel)
                .where(ProfileModel.phone == phone)
                .options(*self._eager_options())
            )
            profile_model = profile.scalar_one_or_none()
            if profile_model is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Такого клиента не существует.",
                )
            return make_profile_schema(profile_model)

    async def get_all_profiles(self) -> dict[str, ProfileStorage]:
        """Возвращает всех клиентов, сохраненных в БД."""
        async with self._db.session_factory() as session:
            profiles = await session.scalars(
                select(ProfileModel).options(*self._eager_options())
            )
            return {
                profile_model.phone: make_profile_schema(profile_model)
                for profile_model in profiles
            }

    async def upsert_user_data(
        self,
        phone: str,
        profile: Profile | None,
        loan_entry: LoanRequestData | None,
    ) -> bool:
        """
        Создание/обновление данных клиента.
        При наличии поля:
        - profile — создаёт/обновляет ПРОФИЛЬ клиента;
        - loan_entry с новым loan_id — добавляет запись в историю;
        - loan_entry с существующим loan_id —
         обновляет поля status и close_date.
        Возможна комбинация действий.
        """
        created_new_profile = False

        if profile is not None:
            created_new_profile = await self._upsert_profile(phone, profile)

        if loan_entry is not None:
            await self._upsert_loan(
                phone,
                loan_entry,
                profile_is_none=profile is None,
            )
        return created_new_profile

    async def _upsert_profile(self, phone: str, profile: Profile) -> bool:
        """
        Создаёт/обновляет профиль клиента в отдельной транзакции.
        Возвращает True, если клиент создан, иначе False.
        """
        async with self._db.session_factory() as session, session.begin():
            profile_model = await session.get(ProfileModel, phone)
            return await update_profile(session, phone, profile_model, profile)

    async def _upsert_loan(
        self,
        phone: str,
        loan_entry: LoanRequestData,
        *,
        profile_is_none: bool,
    ) -> None:
        """Создаёт/обновляет запись в истории в отдельной транзакции."""
        async with self._db.session_factory() as session, session.begin():
            if (
                profile_is_none
                and await session.get(ProfileModel, phone) is None
            ):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Такого клиента не существует.",
                )
            existing_loan = await validate_loan_entry(session, loan_entry)
            await update_loan_entry(
                session, phone, loan_entry, existing_loan=existing_loan
            )


db_storage = DBStorage(db_dependency)
