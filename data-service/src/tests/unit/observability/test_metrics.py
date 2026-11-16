from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import metrics as prom_metrics

from app.constants import EXCLUDED_HANDLERS, SERVICE_NAME
from app.observability import metrics


def test_setup_metrics() -> None:
    """Проверяет настройку Instrumentator и экспонирование /metrics."""
    app = FastAPI()
    instrumentator = MagicMock()
    with (
        patch.object(
            metrics,
            "Instrumentator",
            return_value=instrumentator,
        ) as instrumentator_cls,
        patch.object(
            prom_metrics,
            "default",
            return_value="DEFAULT_METRIC",
        ) as default_metric,
    ):
        metrics.setup_metrics(app)
    instrumented = instrumentator.instrument.return_value

    instrumentator_cls.assert_called_once_with(
        should_group_status_codes=True,
        should_ignore_untemplated=True,
        should_respect_env_var=False,
        should_instrument_requests_inprogress=True,
        excluded_handlers=list(EXCLUDED_HANDLERS),
        inprogress_name="http_requests_inprogress",
        inprogress_labels=True,
        env_var_name="ENABLE_METRICS",
    )
    default_metric.assert_called_once_with(
        custom_labels={"service_name": SERVICE_NAME},
    )
    instrumentator.add.assert_called_once_with("DEFAULT_METRIC")
    instrumentator.instrument.assert_called_once_with(app)
    instrumented.expose.assert_called_once_with(
        app,
        endpoint="/metrics",
        include_in_schema=False,
    )
