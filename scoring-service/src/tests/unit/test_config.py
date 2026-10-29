from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config.config import (
    CONFIG_PATH,
    DEFAULT_ENV,
    ENV_VARIABLE,
    load_config
)


def test_loads_dev_config(monkeypatch: pytest.MonkeyPatch) -> None:
    """Загрузка dev-конфига."""
    monkeypatch.delenv(ENV_VARIABLE, raising=False)

    config = load_config()

    assert config.data_service.base_url
    assert config.data_service.timeout > 0
    assert config.data_service.retries.max_attempts >= 1
    assert config.data_service.retries.delay >= 0


@pytest.mark.parametrize("env", ["dev", "test"])
def test_loads_explicit_env(env: str) -> None:
    """Загрузка конкретного окружения."""
    config = load_config(env=env)   # type: ignore[arg-type]

    assert config.data_service.base_url


def test_reads_env_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Окружение берётся из APP_ENV."""
    monkeypatch.setenv(ENV_VARIABLE, "test")

    config = load_config()

    assert config.data_service.base_url


def test_invalid_env_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Недопустимое значение APP_ENV."""
    monkeypatch.setenv(ENV_VARIABLE, "variable")

    with pytest.raises(ValueError):
        load_config()


def test_missing_file() -> None:
    """Отсутствующий файл конфигурации."""
    missing_env = "missing_file"

    with pytest.raises((FileNotFoundError, ValueError)):
        load_config(env=missing_env)   # type: ignore[arg-type]


def test_config_directory_exists() -> None:
    """Каталог config существует и содержит дефолтный env."""
    assert CONFIG_PATH.is_dir()
    assert (CONFIG_PATH / f"{DEFAULT_ENV}.yaml").is_file()
