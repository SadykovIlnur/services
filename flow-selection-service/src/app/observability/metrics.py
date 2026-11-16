from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator, metrics

from app.constants import EXCLUDED_HANDLERS, SERVICE_NAME


def setup_metrics(app: FastAPI) -> None:
    """
    Подключает сбор RED-метрик Prometheus для flow-selection-service.

    - Rate:    http_requests_total
    - Errors:  http_requests_total{status="5.."}
    - Duration: http_request_duration_seconds (histogram)

    Метка service_name="flow-selection-service".
    """
    instrumentator = Instrumentator(
        should_group_status_codes=True,
        should_ignore_untemplated=True,
        should_respect_env_var=False,
        should_instrument_requests_inprogress=True,
        excluded_handlers=list(EXCLUDED_HANDLERS),
        inprogress_name="http_requests_inprogress",
        inprogress_labels=True,
        env_var_name="ENABLE_METRICS",
    )

    instrumentator.add(
        metrics.default(
            custom_labels={"service_name": SERVICE_NAME},
        )
    )

    instrumentator.instrument(app).expose(
        app,
        endpoint="/metrics",
        include_in_schema=False,
    )
