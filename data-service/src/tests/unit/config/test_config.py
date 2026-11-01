import pytest

from app.config.config import (
    AppConfig,
    CONFIG_PATH,
    DEFAULT_ENV,
    ENV_VARIABLE,
    KafkaConfig,
    load_config
)


def test_loads_dev_config(monkeypatch: pytest.MonkeyPatch) -> None:
    """Загрузка dev-конфига."""
    monkeypatch.delenv(ENV_VARIABLE, raising=False)
    config = load_config()
    assert isinstance(config, AppConfig)
    assert isinstance(config.kafka, KafkaConfig)
    assert config.kafka.bootstrap_servers == "localhost:9092"
    assert config.kafka.topic == "scoring_results"
    assert config.kafka.group_id == "data-service"


@pytest.mark.parametrize("env", ["dev", "test"])
def test_loads_explicit_env(env: str) -> None:
    """Загрузка конкретного окружения."""
    config = load_config(env=env)   # type: ignore[arg-type]
    assert isinstance(config, AppConfig)
    assert config.kafka.topic == "scoring_results"
    assert config.kafka.group_id == "data-service"
    assert config.kafka.bootstrap_servers


def test_reads_env_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Окружение берётся из APP_ENV."""
    monkeypatch.setenv(ENV_VARIABLE, "test")
    config = load_config()
    assert isinstance(config, AppConfig)
    assert config.kafka.topic == "scoring_results"


def test_invalid_env_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Недопустимое значение APP_ENV."""
    monkeypatch.setenv(ENV_VARIABLE, "variable")
    with pytest.raises(ValueError):
        load_config()


def test_default_env_used_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    """При отсутствии APP_ENV используется DEFAULT_ENV."""
    monkeypatch.delenv(ENV_VARIABLE, raising=False)
    config = load_config()
    assert DEFAULT_ENV == "dev"
    assert config.kafka.topic == "scoring_results"


def test_missing_file() -> None:
    """Отсутствующий файл конфигурации."""
    missing_env = "missing_file"
    with pytest.raises((FileNotFoundError, ValueError)):
        load_config(env=missing_env)   # type: ignore[arg-type]


def test_config_directory_exists() -> None:
    """Каталог config существует и содержит дефолтный env."""
    assert CONFIG_PATH.is_dir()
    assert (CONFIG_PATH / f"{DEFAULT_ENV}.yaml").is_file()
