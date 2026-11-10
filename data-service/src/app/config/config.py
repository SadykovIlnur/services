import os
from pathlib import Path
from typing import Final, Literal, cast

from pydantic import BaseModel, ConfigDict
import yaml


type Environment = Literal["dev", "test", "prod"]

DEFAULT_ENV: Final[Environment] = "dev"

ENV_VARIABLE: Final[str] = "APP_ENV"

CONFIG_PATH: Final[Path] = Path(__file__).resolve().parent


class KafkaConfig(BaseModel):
    """Параметры подключения к Kafka."""

    bootstrap_servers: str
    topic: str
    group_id: str

    model_config = ConfigDict(extra="forbid")


class AppConfig(BaseModel):
    """Корневая конфигурация сервиса."""

    kafka: KafkaConfig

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
