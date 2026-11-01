from typing import Any

import pytest
from fastapi import status
from fastapi.testclient import TestClient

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

    def test_create_only_profile(self, client: TestClient) -> None:
        """Создание только профиля"""
        phone = "79999999999"
        profile = make_profile(
            age=25,
            monthly_income=50_000,
            employment_type=FULL_TIME,
            has_property=False,
        )

        response = client.put(
            "/user-data",
            json=make_user_data(phone=phone, profile=profile),
        )
        get_response = client.get("/user-data", params={"phone": phone})
        response_data = get_response.json()

        assert response.status_code == status.HTTP_201_CREATED
        assert response_data["phone"] == "79999999999"
        assert response_data["profile"] == profile
        assert response_data["history"] == []

    def test_create_profile_and_history(
        self, client: TestClient
    ) -> None:
        """Создание профиля и кредитной истории."""
        phone = "79999999999"
        profile = make_profile()
        loan_entry = make_loan_entry(loan_id="loan_79999999999_20250101120000")

        response = client.put(
            "/user-data",
            json=make_user_data(
                phone=phone, profile=profile, loan_entry=loan_entry
            ),
        )
        get_response = client.get("/user-data", params={"phone": phone})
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
    def test_create_profile_with_different_employment_type(
        self, client: TestClient, employment_type: str
    ) -> None:
        """Создание клиента с разным типом занятости."""
        phone = "79999999998"
        profile = make_profile(employment_type=employment_type)

        response = client.put(
            "/user-data",
            json=make_user_data(phone=phone, profile=profile),
        )
        get_response = client.get(
            "/user-data", params={"phone": phone}
        )

        assert response.status_code == status.HTTP_201_CREATED
        assert (
            get_response.json()["profile"]["employment_type"]
            == employment_type
        )


class TestPutUserDataUpdate:
    """PUT-запросы с обновлением существующих клиентов (HTTP 200)."""

    def test_update_existing_profile(
        self, client: TestClient, seed_storage
    ) -> None:
        """Обновление профиля без изменения истории."""
        seed_storage([
            (
                PHONE,
                make_profile_obj(age=30, monthly_income=80_000),
                [
                    make_loan_obj(loan_id="loan_79111111116_20250101120000"),
                    make_loan_obj(loan_id="loan_79111111116_20250101120000"),
                ],
            )
        ])
        new_profile = make_profile(
            age=40,
            monthly_income=100_000,
            employment_type=FREELANCE,
            has_property=True,
        )

        response = client.put(
            "/user-data",
            json=make_user_data(phone=PHONE, profile=new_profile),
        )
        get_response = client.get("/user-data", params={"phone": PHONE})
        response_data = get_response.json()

        assert response.status_code == status.HTTP_200_OK
        assert response_data["profile"]["age"] == 40
        assert response_data["profile"]["employment_type"] == FREELANCE
        assert len(response_data["history"]) == 2

    def test_add_new_loan_record(
        self, client: TestClient, seed_storage
    ) -> None:
        """Добавление кредитной записи."""
        phone = "79111111116"
        seed_storage([(phone, make_profile_obj(), [])])
        loan_entry = make_loan_entry(
            loan_id="loan_79111111116_20250101120000",
            amount=50_000,
            term_days=60,
            close_date="2025-03-01",
        )

        response = client.put(
            "/user-data",
            json=make_user_data(phone=phone, loan_entry=loan_entry),
        )
        get_response = client.get(
            "/user-data", params={"phone": phone}
        )
        response_data = get_response.json()

        assert response.status_code == status.HTTP_200_OK
        assert len(response_data["history"]) == 1
        assert (
            response_data["history"][0]["loan_id"]
            == "loan_79111111116_20250101120000"
        )

    def test_update_profile_and_add_loan_at_once(
        self, client: TestClient, seed_storage
    ) -> None:
        """Обновление профиля и истории одной транзакцией."""
        phone = "79111111116"
        seed_storage([(phone, make_profile_obj(age=30), [])])
        new_profile = make_profile(age=45, monthly_income=120_000)
        loan_entry = make_loan_entry(loan_id="loan_79111111116_20250101120000")

        response = client.put(
            "/user-data",
            json=make_user_data(
                phone=phone,
                profile=new_profile,
                loan_entry=loan_entry,
            ),
        )
        get_response = client.get(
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

    def test_update_close_date_only(
        self, client: TestClient, seed_storage
    ) -> None:
        """
        Обновление только close_date.
        """
        phone = "79111111112"
        seed_storage([
            (
                phone,
                make_profile_obj(),
                [make_loan_obj(loan_id="loan_79111111112_20230115120000")],
            )
        ])

        response = client.put(
            "/user-data",
            json=make_user_data(
                phone=phone,
                loan_entry=make_loan_entry(
                    loan_id="loan_79111111112_20230115120000",
                    partial=True,
                    close_date="2026-09-09",
                ),
            ),
        )

        get_response = client.get(
            "/user-data", params={"phone": phone}
        )
        response_data = get_response.json()
        loan_record = response_data["history"][0]

        assert response.status_code == status.HTTP_200_OK
        assert len(response_data["history"]) == 1
        assert loan_record["close_date"] == "2026-09-09"

    def test_update_loan_to_open_back_without_close_date(
        self, client: TestClient, seed_storage
    ) -> None:
        """Перевод кредитной записи обратно в open со сбросом close_date."""
        phone = "79111111112"
        seed_storage([
            (
                phone,
                make_profile_obj(),
                [make_loan_obj(loan_id="loan_79111111112_20230115120000")],
            )
        ])

        response = client.put(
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
        get_response = client.get("/user-data", params={"phone": phone})
        response_data = get_response.json()
        loan_record = response_data["history"][0]

        assert response.status_code == status.HTTP_200_OK
        assert len(response_data["history"]) == 1
        assert loan_record["loan_id"] == "loan_79111111112_20230115120000"
        assert loan_record["status"] == OPEN
        assert loan_record["close_date"] is None

    def test_add_second_loan_to_existing_history(
        self, client: TestClient, seed_storage
    ) -> None:
        """Добавление второй записи к клиенту с непустой историей."""
        phone = "79111111111"
        seed_storage([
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

        response = client.put("/user-data", json=request_data)
        get_response = client.get("/user-data", params={"phone": phone})
        response_data = get_response.json()
        loan_ids = {record["loan_id"] for record in response_data["history"]}

        assert response.status_code == status.HTTP_200_OK
        assert len(response_data["history"]) == 3
        assert loan_ids == {
            "loan_79111111111_20230115120000",
            "loan_79111111111_20240115120000",
            VALID_LOAN_ID,
        }

    def test_update_profile_only(
        self, client: TestClient, seed_storage
    ) -> None:
        """Обновление только profile не меняя кредитную историю."""
        phone = "79111111111"
        seed_storage([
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

        history_before = client.get(
            "/user-data", params={"phone": phone}
        ).json()["history"]
        response = client.put("/user-data", json=request_data)
        history_after = client.get(
            "/user-data", params={"phone": phone}
        ).json()["history"]

        assert response.status_code == status.HTTP_200_OK
        assert history_after == history_before


class TestPutUserDataErrors:
    """PUT-запросы с ошибками. (HTTP 422/404)."""

    def test_loan_entry_for_unknown_profile(self, client: TestClient) -> None:
        """Ошибка 404: несуществующий клиент."""
        request_data = make_user_data(
            phone="79999999999",
            loan_entry=make_loan_entry(partial=True),
        )

        response = client.put("/user-data", json=request_data)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_missing_both_fields(self, client: TestClient) -> None:
        """Невалидный запрос с отсутствующими полями profile и loan_entry."""
        request_data = make_user_data(phone=PHONE)

        response = client.put("/user-data", json=request_data)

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
    def test_invalid_phone_data(self, client: TestClient, phone) -> None:
        """Невалидные данные (номер телефона)."""
        request_data = make_user_data(
            phone=phone,
            profile=make_profile(),
        )

        response = client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)

    @pytest.mark.parametrize(
        "age",
        [
            pytest.param(SCHEMAS_MIN_AGE - 1, id="one_below_min"),
            pytest.param(SCHEMAS_MAX_AGE + 1, id="one_above_max"),
            pytest.param(-5, id="negative"),
        ],
    )
    def test_invalid_age_data(self, client: TestClient, age) -> None:
        """Невалидные данные (возраст)."""
        request_data = make_user_data(
            phone=PHONE,
            profile=make_profile(age=age),
        )

        response = client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)

    @pytest.mark.parametrize(
        "loan_id",
        [
            pytest.param("", id="empty_loan_id"),
            pytest.param(
                "loan_79123456789_2024011512000", id="short_timestamp"
            ),
            pytest.param(
                "loan_79123456789_202401151200001", id="long_timestamp"
            ),
            pytest.param("loan_7912345678_20240115120000", id="short_phone"),
            pytest.param(
                "loan_99123456789_20240115120000", id="phone_not_start_with_7"
            ),
            pytest.param("79123456789_20240115120000", id="no_loan_prefix"),
            pytest.param(
                "loan-79123456789-20240115120000", id="wrong_devider"
            ),
        ],
    )
    def test_invalid_loan_id(self, client: TestClient, loan_id) -> None:
        """Невалидные данные (loan_id)."""
        request_data = make_user_data(
            phone=PHONE,
            loan_entry=make_loan_entry(
                loan_id=loan_id,
                partial=True,
                amount=100_000,
            ),
        )

        response = client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)

    def test_open_forbids_close_date(self, client: TestClient) -> None:
        """close_date запрещён при status=open."""
        request_data = make_user_data(
            phone=PHONE,
            loan_entry=make_loan_entry(
                partial=True, status=OPEN, close_date="2025-01-01",
            ),
        )

        response = client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)

    def test_close_date_before_issue_date(
        self, client: TestClient, seed_storage
    ) -> None:
        """close_date раньше issue_date."""
        phone = "79111111112"
        loan_id = "loan_79111111112_20230115120000"
        seed_storage([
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

        response = client.put("/user-data", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_closed_loan_without_close_date(
        self, client: TestClient, seed_storage
    ) -> None:
        """Перевод open в closed без close_date."""
        phone = "79111111114"
        loan_id = "loan_79111111114_20240116120000"
        seed_storage([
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

        response = client.put("/user-data", json=request_data)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_new_loan_with_partial_data_fails(
        self, client: TestClient
    ) -> None:
        """Попытка добавить неполную кредитную запись с новым loan_id."""
        request_data = make_user_data(
            phone="79111111116",
            loan_entry=make_loan_entry(partial=True, amount=100_000),
        )

        response = client.put("/user-data", json=request_data)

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
    def test_update_loan_entry_with_rejected_fields(
        self,
        client: TestClient,
        seed_storage,
        rejected_field: dict[str, Any],
    ) -> None:
        """Обновление запрещенных полей кредитной записи."""
        phone = "79111111112"
        loan_id = "loan_79111111112_20230115120000"
        seed_storage([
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
        response = client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)

    def test_profile_rejects_extra_field(self, client: TestClient) -> None:
        """Запрещены дополнительные поля (в profile)."""
        request_data = make_user_data(
            phone=PHONE,
            profile=make_profile(extra_field="extra_field"),
        )

        response = client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)

    def test_loan_entry_rejects_extra_field(self, client: TestClient) -> None:
        """Запрещены дополнительные поля (в loan_entry)."""
        request_data = make_user_data(
            phone=PHONE,
            loan_entry=make_loan_entry(
                partial=True, extra_field="extra_field"
            ),
        )

        response = client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)

    def test_request_rejects_extra_field(self, client: TestClient) -> None:
        """Запрещены дополнительные поля (в request)."""
        request_data = make_user_data(
            phone=PHONE,
            profile=make_profile(),
            extra_field="extra_field",
        )

        response = client.put("/user-data", json=request_data)

        assert (response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT)
