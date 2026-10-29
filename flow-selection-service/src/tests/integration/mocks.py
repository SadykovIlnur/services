from dataclasses import dataclass, field

import httpx
from fastapi import status


@dataclass
class DataServiceMock:
    """Настраиваемый мок HTTP-ответов data-service."""

    existing_phones: set[str] = field(default_factory=set)
    fail_mode: str | None = None
    requests: list[httpx.Request] = field(default_factory=list)

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.fail_mode == "timeout":
            raise httpx.TimeoutException("timeout", request=request)
        if self.fail_mode == "5xx":
            return httpx.Response(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        if self.fail_mode == "4xx":
            return httpx.Response(
                status_code=status.HTTP_400_BAD_REQUEST,
                json={"detail": "bad request"},
            )

        phone = request.url.params.get("phone")
        if phone in self.existing_phones:
            return httpx.Response(
                status_code=status.HTTP_200_OK,
                json={
                    "phone": phone,
                    "profile": {
                        "age": 30,
                        "monthly_income": 80_000,
                        "employment_type": "full_time",
                        "has_property": True,
                    },
                    "history": [],
                },
            )
        return httpx.Response(
            status_code=status.HTTP_404_NOT_FOUND,
            json={"detail": "Такого клиента не существует."},
        )
