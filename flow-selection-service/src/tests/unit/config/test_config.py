import pytest
from pydantic import ValidationError

from app.config.config import (
    CONFIG_PATH,
    DataServiceConfig,
    RedisConfig,
    RetriesConfig,
    load_config
)
from app.constants import DEFAULT_ENV, ENV_VARIABLE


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


def test_retries_config_rejects_zero_attempts() -> None:
    """RetriesConfig: max_attempts >= 1."""
    with pytest.raises(ValidationError):
        RetriesConfig(max_attempts=0, delay=0.0)


def test_retries_config_rejects_negative_delay() -> None:
    """RetriesConfig: delay >= 0."""
    with pytest.raises(ValidationError):
        RetriesConfig(max_attempts=1, delay=-0.1)


def test_data_service_config_timeout_more_than_zero() -> None:
    """DataServiceConfig: timeout > 0."""
    with pytest.raises(ValidationError):
        DataServiceConfig(
            base_url="http://data-service",
            timeout=0.0,
            retries=RetriesConfig(max_attempts=1, delay=0.0),
        )


def test_redis_config_ttl_more_than_zero() -> None:
    """RedisConfig: ttl >= 1."""
    with pytest.raises(ValidationError):
        RedisConfig(
            url="http://data-service",
            ttl=0,
            timeout=1.0
        )


def test_retries_config_forbids_extra_fields() -> None:
    """RetriesConfig запрещены дополнительные поля."""
    with pytest.raises(ValidationError):
        RetriesConfig.model_validate(
            {
                "max_attempts": 1,
                "delay": 0.0,
                "extextra_fieldra": "extra_field"
            }
        )


def test_data_service_config_forbids_extra_fields() -> None:
    """DataServiceConfig запрещены дополнительные поля."""
    with pytest.raises(ValidationError):
        DataServiceConfig.model_validate(
            {
                "base_url": "http://data-service",
                "timeout": 1.0,
                "retries": {"max_attempts": 1, "delay": 0.0},
                "extra_field": "extra_field",
            }
        )


def test_redis_config_forbids_extra_fields() -> None:
    """RedisConfig запрещены дополнительные поля."""
    with pytest.raises(ValidationError):
        RedisConfig.model_validate(
            {
                "url": "redis://localhost:6379/0",
                "ttl": 60,
                "timeout": 1.0,
                "extra_field": "extra_field",
            }
        )