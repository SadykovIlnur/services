from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.profile import Profile as ProfileModel
from app.schemas.loan_history import LoanHistory
from app.schemas.profile import Profile
from app.services.profile_services import (
    add_loan_from_kafka_message,
    update_profile,
)


class KafkaEventService:
    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> None:
        self._session_factory = session_factory

    async def make_kafka_message_event(
        self,
        phone: str,
        profile: Profile | None,
        loan_entry: LoanHistory,
    ) -> bool:
        """
        Идемпотентно применяет событие скоринга из Kafka:
        - если клиента нет и передан profile — создаёт нового, True;
        - если клиента нет и profile is None — KeyError;
        - если loan_id уже есть — ничего не делает, False;
        - иначе добавляет запись, True.
        """
        async with self._session_factory() as session, session.begin():
            profile_model = await session.get(ProfileModel, phone)
            if profile_model is None:
                if profile is None:
                    raise KeyError("Такого клиента не существует.")
                await update_profile(session, phone, None, profile)
            elif profile is not None:
                await update_profile(session, phone, profile_model, profile)

            return await add_loan_from_kafka_message(
                session, phone, loan_entry
            )
