import pytest
from pydantic import ValidationError

from app.config.config import (
    CONFIG_PATH,
    RedisConfig,
    RetriesConfig,
    load_config,
)
from app.constants import ATTEMPTS_WINDOW, DEFAULT_ENV, ENV_VARIABLE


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


def _retries(max_attempts: int = 1, delay: float = 0.0) -> RetriesConfig:
    return RetriesConfig(max_attempts=max_attempts, delay=delay)


def _redis_config(**overrides: object) -> RedisConfig:
    data: dict[str, object] = {
        "url": "redis://localhost:6379/0",
        "timeout": 1.0,
        "retries": _retries(),
    }
    data.update(overrides)
    return RedisConfig(**data)  # type: ignore[arg-type]


def test_ttl_equal_window_allowed() -> None:
    """Валидация RedisConfig."""
    config = _redis_config(ttl=ATTEMPTS_WINDOW)

    assert config.ttl == ATTEMPTS_WINDOW


def test_ttl_below_window_rejected() -> None:
    """Валидация RedisConfig."""
    with pytest.raises(ValidationError):

        _redis_config(ttl=ATTEMPTS_WINDOW - 1)
