import os
from pathlib import Path
from typing import Final, Literal, cast

from pydantic import BaseModel, ConfigDict, Field
import yaml


type Environment = Literal["dev", "test", "prod"]

DEFAULT_ENV: Final[Environment] = "dev"

ENV_VARIABLE: Final[str] = "APP_ENV"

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
    ttl: int = Field(..., ge=1, description="TTL (в сек.)")
    timeout: float = Field(..., gt=0, description="Таймаут операций, (сек.)")

    model_config = ConfigDict(extra="forbid")


class AppConfig(BaseModel):
    """Корневая конфигурация сервиса."""

    data_service: DataServiceConfig
    redis: RedisConfig

    model_config = ConfigDict(extra="forbid")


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
    return AppConfig.model_validate(raw_config)
