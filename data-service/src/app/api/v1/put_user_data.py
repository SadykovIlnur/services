from fastapi import APIRouter, Response, status

from app.schemas.user_data import UserDataRequest
from app.storage.in_memory_storage import in_memory_storage


router = APIRouter(prefix="/user-data", tags=["User Data"])


@router.put(
    "",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_201_CREATED: {
            "description": "Successful client creation.",
        },
    },
)
async def put_user_data(request_data: UserDataRequest) -> Response:
    """
    Создание/обновление данных клиента.
    При наличии поля:
    - profile — создаёт/обновляет ПРОФИЛЬ клиента;
    - loan_entry с новым loan_id — добавляет запись в список истории;
    - loan_entry с существующим `loan_id` — обновляет переданные поля;
    Возможна комбинация действий.
    """
    created_new_profile = await in_memory_storage.upsert_user_data(
        phone=request_data.phone,
        profile=request_data.profile,
        loan_entry=request_data.loan_entry,
    )

    return Response(
        status_code=(
            status.HTTP_201_CREATED
            if created_new_profile
            else status.HTTP_200_OK
        )
    )
