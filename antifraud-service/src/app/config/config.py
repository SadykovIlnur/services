import os
from pathlib import Path
from typing import Final, Self, cast

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)
import yaml

from app.constants import (
    ATTEMPTS_WINDOW,
    DEFAULT_ENV,
    ENV_VARIABLE,
    REDIS_KEY,
    Environment,
)


CONFIG_PATH: Final[Path] = Path(__file__).resolve().parent


class RetriesConfig(BaseModel):
    """Параметры повторных попыток HTTP-клиента."""

    max_attempts: int = Field(..., ge=1, description="Число попыток (>= 1).")
    delay: float = Field(..., ge=0, description="Пауза между попытками.")

    model_config = ConfigDict(extra="forbid")


class DataServiceConfig(BaseModel):
    """Параметры подключения к data-service."""

    base_url: str
    timeout: float = Field(..., gt=0)
    retries: RetriesConfig

    model_config = ConfigDict(extra="forbid")


class RedisConfig(BaseModel):
    """Параметры подключения к Redis и настройки кэша."""

    url: str
    ttl: int = Field(default=ATTEMPTS_WINDOW, ge=1, description="TTL (в сек.)")
    timeout: float = Field(..., gt=0, description="Таймаут операций, (сек.)")
    retries: RetriesConfig
    key_prefix: str = Field(default=REDIS_KEY)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_ttl(self) -> Self:
        "ttl должен быть >= ATTEMPTS_WINDOW."
        if self.ttl < ATTEMPTS_WINDOW:
            raise ValueError("ttl должен быть не меньше ATTEMPTS_WINDOW.")
        return self


class AppConfig(BaseSettings):
    """Корневая конфигурация сервиса."""

    data_service: DataServiceConfig
    redis: RedisConfig

    model_config = SettingsConfigDict(
        env_prefix="",
        env_nested_delimiter="__",
        extra="ignore",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],  # noqa: ARG003
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return (
            env_settings,
            init_settings,
            dotenv_settings,
            file_secret_settings,
        )


def _resolve_env() -> Environment:
    """Определяет окружение из переменной окружения ``APP_ENV``."""
    raw_env = os.getenv(ENV_VARIABLE, DEFAULT_ENV)
    if raw_env not in ("dev", "test", "prod"):
        raise ValueError(
            f"Недопустимое значение {ENV_VARIABLE}. "
            "Выбери из: dev, test, prod."
        )
    return cast(Environment, raw_env)


def load_config(env: Environment | None = None) -> AppConfig:
    """Загружает и валидирует конфигурацию приложения."""
    resolved_env = env if env is not None else _resolve_env()
    config_path = CONFIG_PATH / f"{resolved_env}.yaml"
    if not config_path.exists():
        raise FileNotFoundError("Конфигурационный файл не найден")
    with config_path.open("r", encoding="utf-8") as config_file:
        raw_config = yaml.safe_load(config_file)
    return AppConfig(**raw_config)
