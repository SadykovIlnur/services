from httpx import AsyncClient
import pytest
from fastapi import status

from app.constants import FULL_TIME, OPEN
from tests.integration.helpers import make_loan_obj, make_profile_obj


async def test_get_profile_and_history(
    client: AsyncClient, seed_storage
) -> None:
    """Возвращает профиль и историю клиента."""
    phone = "79111111111"
    await seed_storage([
        (
            phone,
            make_profile_obj(
                age=30,
                monthly_income=80_000,
                employment_type=FULL_TIME,
                has_property=True,
            ),
            [
                make_loan_obj(loan_id="loan_79111111111_20230115120000"),
                make_loan_obj(loan_id="loan_79111111111_20240115120000"),
            ],
        )
    ])

    response = await client.get("/user-data", params={"phone": phone})
    response_data = response.json()
    loan_ids = {record["loan_id"] for record in response_data["history"]}

    assert response.status_code == status.HTTP_200_OK
    assert response_data["phone"] == "79111111111"
    assert response_data["profile"]["age"] == 30
    assert response_data["profile"]["monthly_income"] == 80_000
    assert response_data["profile"]["employment_type"] == FULL_TIME
    assert len(response_data["history"]) == 2
    assert loan_ids == {
        "loan_79111111111_20230115120000",
        "loan_79111111111_20240115120000",
    }


async def test_get_user_with_open_loan(
    client: AsyncClient, seed_storage
) -> None:
    """Возвращает профиль с записью в истории (close_date = null)."""
    phone = "79111111114"
    await seed_storage([
        (
            phone,
            make_profile_obj(age=35, monthly_income=60_000),
            [
                make_loan_obj(
                    loan_id="loan_79111111114_20240116120000",
                    status=OPEN,
                    close_date=None,
                )
            ],
        )
    ])

    response = await client.get("/user-data", params={"phone": phone})
    history = response.json()["history"]

    assert response.status_code == status.HTTP_200_OK
    assert len(history) == 1
    assert history[0]["status"] == OPEN
    assert history[0]["close_date"] is None


async def test_get_profile_with_empty_history(
    client: AsyncClient, seed_storage
) -> None:
    """Возвращает профиль с пустой историей."""
    phone = "79111111116"
    await seed_storage([(phone, make_profile_obj(), [])])

    response = await client.get("/user-data", params={"phone": phone})

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["history"] == []


async def test_get_not_exist_profile(client: AsyncClient) -> None:
    """Попытка вернуть несуществующий профиль."""
    response = await client.get("/user-data", params={"phone": "79999999999"})

    assert response.status_code == status.HTTP_404_NOT_FOUND


async def test_get_profile_without_phone(client: AsyncClient) -> None:
    """Попытка вернуть профиль без поля обязательного phone."""
    response = await client.get("/user-data")

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.parametrize(
    "phone",
    [
        pytest.param("7123456789", id="10_digits"),
        pytest.param("712345678910", id="12_digits"),
        pytest.param("99123456789", id="first_digit_not_7"),
        pytest.param("7qwertyuiop", id="non_digits"),
        pytest.param("", id="no_phone"),
    ],
)
async def test_get_profile_with_invalid_phone(
    client: AsyncClient,
    phone: str
) -> None:
    """Провальные запросы с неправильным номером телефона."""
    response = await client.get("/user-data", params=phone)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
