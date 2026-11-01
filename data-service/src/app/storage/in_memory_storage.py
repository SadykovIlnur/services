import asyncio
from dataclasses import dataclass, field
from typing import Any, cast

from fastapi import HTTPException, status
from fastapi.encoders import jsonable_encoder
from pydantic import ValidationError

from app.constants import UPDATE_LOAN_FIELDS
from app.schemas.loan_history import LoanHistory, LoanRequestData
from app.schemas.profile import Profile


@dataclass
class ProfileStorage:
    """Единица хранилища данных: профиль клиента и кредитная история."""

    profile: Profile
    history: list[LoanHistory] = field(default_factory=list)


class InMemoryStorage:
    """
    Асинхронное потокобезопасное in-memory хранилище данных
    профилей клиентов и кредитных историй.
    """

    def __init__(self) -> None:
        self._profile_base: dict[str, ProfileStorage] = {}
        self._lock = asyncio.Lock()

    async def get_profile(self, phone: str) -> ProfileStorage:
        """Возвращает профиль клиента по номеру телефона."""
        async with self._lock:
            client_profile = self._profile_base.get(phone)
        if client_profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Такого клиента не существует.",
            )
        return client_profile

    async def get_all_profiles(self) -> dict[str, ProfileStorage]:
        """
        Возвращает всех клиентов, сохраненных в памяти (для debug-endpoint).
        """
        async with self._lock:
            return dict(self._profile_base)

    async def count_clients(self) -> int:
        """Возвращает кол-во клиентов, сохраненных в памяти."""
        async with self._lock:
            return len(self._profile_base)

    async def clear(self) -> None:
        """Очищает InMemoryStorage."""

        async with self._lock:
            self._profile_base.clear()

    async def upsert_user_data(
        self,
        phone: str,
        profile: Profile | None,
        loan_entry: LoanRequestData | None,
    ) -> bool:
        """
        Создание/обновление данных клиента в одном локе.
        При наличии поля:
        - profile — создаёт/обновляет ПРОФИЛЬ клиента;
        - loan_entry с новым loan_id — добавляет запись в список истории;
        - loan_entry с существующим `loan_id` —
        обновляет поля status и close_date;
        Возможна комбинация действий.
        """
        async with self._lock:
            client_profile = self._profile_base.get(phone)

            if client_profile is None and profile is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Такого клиента не существует.",
                )

            if profile is not None:
                client_profile, created_new_profile = (
                    self._create_or_update_profile(
                        phone=phone,
                        client_profile=client_profile,
                        profile=profile,
                    )
                )
            else:
                client_profile = cast(ProfileStorage, client_profile)
                created_new_profile = False
            if loan_entry is not None:
                client_profile.history = self._create_or_update_loan(
                    client_profile.history,
                    loan_entry,
                )

            return created_new_profile

    async def make_kafka_message_event(
        self,
        phone: str,
        profile: Profile | None,
        loan_entry: LoanHistory,
    ) -> bool:
        """
        Идемпотентно применяет событие скоринга из Kafka:
        - если клиента нет и передан profile — создаёт нового, True.
        - если клиента нет и profile is None — KeyError.
        - если loan_id уже есть — ничего не делает, False.
        - иначе добавляет запись, True.
        """
        async with self._lock:
            client_profile = self._profile_base.get(phone)
            if client_profile is None:
                if profile is None:
                    raise KeyError(
                        f"Клиент phone={phone} отсутствует в базе, "
                        "в ивенте отсутствует profile для создания клиента. "
                        "Событие пропущено."
                    )
                client_profile = ProfileStorage(profile=profile)
                self._profile_base[phone] = client_profile
            elif profile is not None:
                client_profile.profile = profile

            if any(
                record.loan_id == loan_entry.loan_id
                for record in client_profile.history
            ):
                return False
            client_profile.history.append(loan_entry)
            return True

    def _create_or_update_loan(
        self,
        history: list[LoanHistory],
        loan_entry: LoanRequestData,
    ) -> list[LoanHistory]:
        """
        Возвращает новый список кредитной истории
        с добавленной/измененной записью. Не меняет существующий список.
        (предварительная валидация)
        """
        for idx, existing_record in enumerate(history):
            if existing_record.loan_id != loan_entry.loan_id:
                continue

            new_fields_data = loan_entry.model_dump(
                exclude_unset=True, exclude={"loan_id"}
            )
            if not new_fields_data:
                return history
            self._validate_update_fields(new_fields_data)
            update_fields = {**existing_record.model_dump(), **new_fields_data}
            validated_history = self._validate_loan_history(update_fields)

            loan_history = list(history)
            loan_history[idx] = validated_history
            return loan_history

        new_record = self._validate_loan_history(loan_entry.model_dump())
        return [*history, new_record]

    def _validate_update_fields(self, new_fields_data: dict[str, Any]) -> None:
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

    def _validate_loan_history(self, data: dict[str, Any]) -> LoanHistory:
        """
        Валидирует данные кредитной записи.
        Преобразует ValidationError в status.HTTP_422.
        """
        try:
            return LoanHistory.model_validate(data)
        except ValidationError as exception:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=jsonable_encoder(exception.errors()),
            ) from exception

    def _create_or_update_profile(
        self,
        phone: str,
        client_profile: ProfileStorage | None,
        profile: Profile,
    ) -> tuple[ProfileStorage, bool]:
        """
        Создаёт/обновляет профиль.
        Возвращает профиль и bool-значение:
        True — если клиент создан, False — если обновлён.
        """
        if client_profile is None:
            client_profile = ProfileStorage(profile=profile)
            self._profile_base[phone] = client_profile
            return client_profile, True

        client_profile.profile = profile
        return client_profile, False

    async def save_profiles(
        self,
        profiles: list[tuple[str, Profile, list[LoanHistory]]],
    ) -> None:
        """Сохраняет профили клиента и их кредитные истории."""
        async with self._lock:
            for phone, profile, history in profiles:
                self._profile_base[phone] = ProfileStorage(
                    profile=profile,
                    history=list(history),
                )


in_memory_storage = InMemoryStorage()
