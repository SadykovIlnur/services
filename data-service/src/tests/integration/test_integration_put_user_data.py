from datetime import UTC, datetime, timedelta
from httpx import AsyncClient
from typing import Any

import pytest
from fastapi import status

from app.constants import (
    CLOSED,
    FREELANCE,
    FULL_TIME,
    OPEN,
    SCHEMAS_MAX_AGE,
    SCHEMAS_MIN_AGE,
)
from tests.constants import PHONE, VALID_LOAN_ID
from tests.integration.helpers import (
    make_loan_entry,
    make_loan_obj,
    make_profile,
    make_profile_obj,
    make_user_data,
)


class TestPutUserDataCreate:
    """PUT-запросы с созданием новых клиентов (HTTP 201)."""

    async def test_create_only_profile(self, client: AsyncClient) -> None:
        """Создание только профиля"""
        phone = "79999999999"
        profile = make_profile(
            age=25,
            monthly_income=50_000,
            employment_type=FULL_TIME,
            has_property=False,
        )

        response = await client.put(
            "/user-data",
            json=make_user_data(phone=phone, profile=profile),
        )
        get_response = await client.get("/user-data", params={"phone": phone})
        response_data = get_response.json()

        assert response.status_code == status.HTTP_201_CREATED
        assert response_data["phone"] == "79999999999"
        assert response_data["profile"] == profile
        assert response_data["history"] == []

    async def test_create_profile_and_history(
        self, client: AsyncClient
    ) -> None:
        """Создание профиля и кредитной истории."""
        phone = "79999999999"
        profile = make_profile()
        loan_entry = make_loan_entry(loan_id="loan_79999999999_20250101120000")

        response = await client.put(
            "/user-data",
            json=make_user_data(
                phone=phone, profile=profile, loan_entry=loan_entry
            ),
        )
        get_response = await client.get("/user-data", params={"phone": phone})
        response_data = get_response.json()

        assert response.status_code == status.HTTP_201_CREATED
        assert len(response_data["history"]) == 1
        assert (
            response_data["history"][0]["loan_id"]
            == "loan_79999999999_20250101120000"
        )

    @pytest.mark.parametrize(
        "employment_type", [FULL_TIME, FREELANCE]
    )
    async def test_create_profile_with_different_employment_type(
        self, client: AsyncClient, employment_type: str
    ) -> None:
        """Создание клиента с разным типом занятости."""
        phone = "79999999998"
        profile = make_profile(employment_type=employment_type)

        response = await client.put(
            "/user-data",
            json=make_user_data(phone=phone, profile=profile),
        )
        get_response = await client.get(
            "/user-data", params={"phone": phone}
        )

        assert response.status_code == status.HTTP_201_CREATED
        assert (
            get_response.json()["profile"]["employment_type"]
            == employment_type
        )


class TestPutUserDataUpdate:
    """PUT-запросы с обновлением существующих клиентов (HTTP 200)."""

    async def test_update_existing_profile(
        self, client: AsyncClient, seed_storage
    ) -> None:
        """Обновление профиля без изменения истории."""
        await seed_storage([
            (
                PHONE,
                make_profile_obj(age=30, monthly_income=80_000),
                [make_loan_obj(loan_id="loan_79111111116_20250101120000")],
            )
        ])
        new_profile = make_profile(
            age=40,
            monthly_income=100_000,
            employment_type=FREELANCE,
            has_property=True,
        )

        response = await client.put(
            "/user-data",
            json=make_user_data(phone=PHONE, profile=new_profile),
        )
        get_response = await client.get("/user-data", params={"phone": PHONE})
        response_data = get_response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["profile"]["age"] == 40
        assert response_data["profile"]["employment_type"] == FREELANCE
        assert len(response_data["history"]) == 1

    async def test_add_new_loan_record(
        self, client: AsyncClient, seed_storage
    ) -> None:
        """Добавление кредитной записи."""
        phone = "79111111116"
        await seed_storage([(phone, make_profile_obj(), [])])
        loan_entry = make_loan_entry(
            loan_id="loan_79111111116_20250101120000",
            amount=50_000,
            term_days=60,
            close_date="2025-03-01",
        )

        response = await client.put(
            "/user-data",
            json=make_user_data(phone=phone, loan_entry=loan_entry),
        )
        get_response = await client.get(
            "/user-data", params={"phone": phone}
        )
        response_data = get_response.json()

        assert response.status_code == status.HTTP_200_OK
        assert len(response_data["history"]) == 1
        assert (
            response_data["history"][0]["loan_id"]
            == "loan_79111111116_20250101120000"
        )

    async def test_update_profile_and_add_loan_at_once(
        self, client: AsyncClient, seed_storage
    ) -> None:
        """Обновление профиля и истории одной транзакцией."""
        phone = "79111111116"
        await seed_storage([(phone, make_profile_obj(age=30), [])])
        new_profile = make_profile(age=45, monthly_income=120_000)
        loan_entry = make_loan_entry(loan_id="loan_79111111116_20250101120000")

        response = await client.put(
            "/user-data",
            json=make_user_data(
                phone=phone,
                profile=new_profile,
                loan_entry=loan_entry,
            ),
        )
        get_response = await client.get(
            "/user-data", params={"phone": phone}
        )
        response_data = get_response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["profile"]["age"] == 45
        assert len(response_data["history"]) == 1
        assert (
            response_data["history"][0]["loan_id"]
            == "loan_79111111116_20250101120000"
        )

    async def test_update_close_date_only(
        self, client: AsyncClient, seed_storage
    ) -> None:
        """
        Обновление только close_date.
        """
        phone = "79111111112"
        new_close_date = (
            datetime.now(tz=UTC) - timedelta(days=100)
        ).date().isoformat()
        await seed_storage([
            (
                phone,
                make_profile_obj(),
                [make_loan_obj(loan_id="loan_79111111112_20230115120000")],
            )
        ])

        response = await client.put(
            "/user-data",
            json=make_user_data(
                phone=phone,
                loan_entry=make_loan_entry(
                    loan_id="loan_79111111112_20230115120000",
                    partial=True,
                    close_date=new_close_date,
                ),
            ),
        )

        get_response = await client.get(
            "/user-data", params={"phone": phone}
        )
        response_data = get_response.json()
        loan_record = response_data["history"][0]

        assert response.status_code == status.HTTP_200_OK
        assert len(response_data["history"]) == 1
        assert loan_record["close_date"] == new_close_date

    async def test_update_loan_to_open_back_without_close_date(
        self, client: AsyncClient, seed_storage
    ) -> None:
        """Перевод кредитной записи обратно в open со сбросом close_date."""
        phone = "79111111112"
        await seed_storage([
            (
                phone,
                make_profile_obj(),
                [make_loan_obj(loan_id="loan_79111111112_20230115120000")],
            )
        ])

        response = await client.put(
            "/user-data",
            json=make_user_data(
                phone=phone,
                loan_entry=make_loan_entry(
                    loan_id="loan_79111111112_20230115120000",
                    partial=True,
                    status=OPEN,
                    close_date=None,
                ),
            ),
        )
        get_response = await client.get("/user-data", params={"phone": phone})
        response_data = get_response.json()
        loan_record = response_data["history"][0]

        assert response.status_code == status.HTTP_200_OK
        assert len(response_data["history"]) == 1
        assert loan_record["loan_id"] == "loan_79111111112_20230115120000"
        assert loan_record["status"] == OPEN
        assert loan_record["close_date"] is None

    async def test_update_loan_to_close_with_close_date(
        self, client: AsyncClient, seed_storage
    ) -> None:
        """Перевод кредитной записи в closed с close_date."""
        phone = "79111111114"
        loan_id = "loan_79111111114_20240116120000"
        await seed_storage([
            (
                phone,
                make_profile_obj(),
                [
                    make_loan_obj(
                        loan_id=loan_id,
                        issue_date="2024-01-16",
                        status=OPEN,
                        close_date=None,
                    ),
                ],
            )
        ])
        new_close_date = (
            datetime.now(tz=UTC) - timedelta(days=100)
        ).date().isoformat()
        request_data = make_user_data(
            phone=phone,
            loan_entry=make_loan_entry(
                loan_id=loan_id,
                partial=True,
                status=CLOSED,
                close_date=new_close_date,
            ),
        )

        response = await client.put("/user-data", json=request_data)
        get_response = await client.get("/user-data", params={"phone": phone})
        response_data = get_response.json()
        loan_record = response_data["history"][0]

        assert response.status_code == status.HTTP_200_OK
        assert loan_record["loan_id"] == loan_id
        assert loan_record["status"] == CLOSED
        assert loan_record["close_date"] == new_close_date

    async def test_add_second_loan_to_existing_history(
        self, client: AsyncClient, seed_storage
    ) -> None:
        """Добавление второй записи к клиенту с непустой историей."""
        phone = "79111111111"
        await seed_storage([
            (
                phone,
                make_profile_obj(),
                [
                    make_loan_obj(loan_id="loan_79111111111_20230115120000"),
                    make_loan_obj(loan_id="loan_79111111111_20240115120000"),
                ],
            )
        ])
        request_data = make_user_data(
            phone=phone,
            loan_entry=make_loan_entry(loan_id=VALID_LOAN_ID),
        )

        response = await client.put("/user-data", json=request_data)
        get_response = await client.get("/user-data", params={"phone": phone})
        response_data = get_response.json()
        loan_ids = {record["loan_id"] for record in response_data["history"]}

        assert response.status_code == status.HTTP_200_OK
        assert len(response_data["history"]) == 3
        assert loan_ids == {
            "loan_79111111111_20230115120000",
            "loan_79111111111_20240115120000",
            VALID_LOAN_ID,
        }

    async def test_update_profile_only(
        self, client: AsyncClient, seed_storage
    ) -> None:
        """Обновление только profile не меняя кредитную историю."""
        phone = "79111111111"
        await seed_storage([
            (
                phone,
                make_profile_obj(),
                [
                    make_loan_obj(loan_id="loan_79111111111_20230115120000"),
                    make_loan_obj(loan_id="loan_79111111111_20240115120000"),
                ],
            )
        ])
        request_data = make_user_data(
            phone=phone,
            profile=make_profile(age=40, employment_type=FREELANCE),
        )

        history_before_response = await client.get(
            "/user-data", params={"phone": phone}
        )
        history_before = history_before_response.json()["history"]
        response = await client.put("/user-data", json=request_data)
        history_after_response = await client.get(
            "/user-data", params={"phone": phone}
        )
        history_after = history_after_response.json()["history"]

        assert response.status_code == status.HTTP_200_OK
        assert history_after == history_before

    async def test_update_loan_without_changes_is_noop(
        self, client: AsyncClient, seed_storage
    ) -> None:
        """loan_entry только с loan_id (статус 200, без изменений)."""
        phone = "79111111112"
        loan_id = "loan_79111111112_20230115120000"
        await seed_storage([
            (phone, make_profile_obj(), [make_loan_obj(loan_id=loan_id)])
        ])
        history_before_response = await client.get(
            "/user-data", params={"phone": phone}
        )
        history_before = history_before_response.json()["history"]
        request_data = make_user_data(
            phone=phone,
            loan_entry=make_loan_entry(loan_id=loan_id, partial=True),
        )

        response = await client.put("/user-data", json=request_data)
        history_after_response = await client.get(
            "/user-data", params={"phone": phone}
        )
        history_after = history_after_response.json()["history"]

        assert response.status_code == status.HTTP_200_OK
        assert history_after == history_before
        assert history_after[0]["loan_id"] == loan_id


class TestPutUserDataErrors:
    """PUT-запросы с ошибками. (HTTP 422/404)."""

    async def test_loan_entry_for_unknown_profile(
        self, client: AsyncClient
    ) -> None:
        """Ошибка 404: несуществующий клиент."""
        request_data = make_user_data(
            phone="79999999999",
            loan_entry=make_loan_entry(partial=True),
        )

        response = await client.put("/user-data", json=request_data)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    async def test_missing_both_fields(self, client: AsyncClient) -> None:
        """Невалидный запрос с отсутствующими полями profile и loan_entry."""
        request_data = make_user_data(phone=PHONE)

        response = await client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)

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
    async def test_invalid_phone_data(
        self, client: AsyncClient, phone
    ) -> None:
        """Невалидные данные (номер телефона)."""
        request_data = make_user_data(
            phone=phone,
            profile=make_profile(),
        )

        response = await client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)

    @pytest.mark.parametrize(
        "age",
        [
            pytest.param(SCHEMAS_MIN_AGE - 1, id="one_below_min"),
            pytest.param(SCHEMAS_MAX_AGE + 1, id="one_above_max"),
            pytest.param(-5, id="negative"),
        ],
    )
    async def test_invalid_age_data(self, client: AsyncClient, age) -> None:
        """Невалидные данные (возраст)."""
        request_data = make_user_data(
            phone=PHONE,
            profile=make_profile(age=age),
        )

        response = await client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)

    @pytest.mark.parametrize(
        "loan_id",
        [
            pytest.param("", id="empty_string"),
            pytest.param(
                "loan_79123456789_2024011512000", id="timestamp_too_short"
            ),
            pytest.param(
                "loan_79123456789_202401151200001", id="timestamp_too_long"
            ),
            pytest.param(
                "loan_7912345678_20240115120000", id="phone_10_digits"
            ),
            pytest.param(
                "loan_99123456789_20240115120000", id="phone_not_start_with_7"
            ),
            pytest.param(
                "79123456789_20240115120000", id="missing_loan_prefix"
            ),
            pytest.param(
                "loan-79123456789-20240115120000", id="invalid_separators"
            ),
        ],
    )
    async def test_invalid_loan_id(self, client: AsyncClient, loan_id) -> None:
        """Невалидные данные (loan_id)."""
        request_data = make_user_data(
            phone=PHONE,
            loan_entry=make_loan_entry(
                loan_id=loan_id,
                partial=True,
                amount=100_000,
            ),
        )

        response = await client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)

    async def test_open_forbids_close_date(self, client: AsyncClient) -> None:
        """close_date запрещён при status=open."""
        request_data = make_user_data(
            phone=PHONE,
            loan_entry=make_loan_entry(
                partial=True, status=OPEN, close_date="2025-01-01",
            ),
        )

        response = await client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)

    async def test_close_date_before_issue_date(
        self, client: AsyncClient, seed_storage
    ) -> None:
        """close_date раньше issue_date."""
        phone = "79111111112"
        loan_id = "loan_79111111112_20230115120000"
        await seed_storage([
            (phone, make_profile_obj(), [make_loan_obj(loan_id=loan_id)])
        ])
        request_data = make_user_data(
            phone=phone,
            loan_entry=make_loan_entry(
                loan_id=loan_id,
                partial=True,
                close_date="2000-01-01",
            ),
        )

        response = await client.put("/user-data", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    async def test_closed_loan_without_close_date(
        self, client: AsyncClient, seed_storage
    ) -> None:
        """Перевод open в closed без close_date."""
        phone = "79111111114"
        loan_id = "loan_79111111114_20240116120000"
        await seed_storage([
            (
                phone,
                make_profile_obj(),
                [
                    make_loan_obj(
                        loan_id=loan_id,
                        status=OPEN,
                        close_date=None,
                    )
                ],
            )
        ])
        request_data = make_user_data(
            phone=phone,
            loan_entry=make_loan_entry(
                loan_id=loan_id,
                partial=True,
                status=CLOSED,
            ),
        )

        response = await client.put("/user-data", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    async def test_new_loan_with_partial_data_fails(
        self, client: AsyncClient
    ) -> None:
        """Попытка добавить неполную кредитную запись с новым loan_id."""
        request_data = make_user_data(
            phone="79111111116",
            loan_entry=make_loan_entry(partial=True, amount=100_000),
        )

        response = await client.put("/user-data", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    @pytest.mark.parametrize(
        "rejected_field",
        [
            {"amount": 500_000},
            {"product_name": "product_name"},
            {"issue_date": "2025-01-01"},
            {"term_days": 100},
        ],
    )
    async def test_update_loan_entry_with_rejected_fields(
        self,
        client: AsyncClient,
        seed_storage,
        rejected_field: dict[str, Any],
    ) -> None:
        """Обновление запрещенных полей кредитной записи."""
        phone = "79111111112"
        loan_id = "loan_79111111112_20230115120000"
        await seed_storage([
            (
                phone,
                make_profile_obj(),
                [make_loan_obj(loan_id=loan_id)],
            )
        ])

        request_data = make_user_data(
            phone=phone,
            loan_entry=make_loan_entry(loan_id=loan_id, **rejected_field),
        )
        response = await client.put("/user-data", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    async def test_create_profile_with_partial_loan_entry(
        self, client: AsyncClient
    ) -> None:
        """Новый профиль с неполным loan_entry."""
        phone = "79999999999"
        request_data = make_user_data(
            phone=phone,
            profile=make_profile(),
            loan_entry=make_loan_entry(
                loan_id=f"loan_{phone}_20250101120000",
                partial=True,
                amount=100_000,
            ),
        )

        response = await client.put("/user-data", json=request_data)
        profile = await client.get("/user-data", params={"phone": phone})

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        assert profile.status_code == status.HTTP_404_NOT_FOUND

    async def test_new_loan_with_partial_data_on_existing_profile(
        self, client: AsyncClient, seed_storage
    ) -> None:
        """Новый loan_id для существующего клиента; данных не хватает."""
        await seed_storage([
            (
                PHONE,
                make_profile_obj(),
                [
                    make_loan_obj(loan_id="loan_79111111111_20230115120000"),
                    make_loan_obj(loan_id="loan_79111111111_20240115120000"),
                ],
            )
        ])
        new_loan_id = "loan_79111111111_20250101120000"
        request_data = make_user_data(
            phone=PHONE,
            loan_entry=make_loan_entry(
                loan_id=new_loan_id,
                partial=True,
                amount=100_000,
            ),
        )

        response = await client.put("/user-data", json=request_data)
        history_response = await client.get(
            "/user-data", params={"phone": PHONE}
        )
        history = history_response.json()["history"]

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        assert len(history) == 2
        assert new_loan_id not in {record["loan_id"] for record in history}
