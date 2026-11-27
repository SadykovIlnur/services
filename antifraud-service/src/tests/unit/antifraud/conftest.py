import pytest

from app.antifraud.antifraud_rules import (
    BaseAntifraudChecks,
    PioneerAntifraudChecks,
    RepeaterAntifraudChecks,
)

@pytest.fixture
def base_checks() -> BaseAntifraudChecks:
    return BaseAntifraudChecks()


@pytest.fixture
def pioneer_checks() -> PioneerAntifraudChecks:
    return PioneerAntifraudChecks()


@pytest.fixture
def repeater_checks() -> RepeaterAntifraudChecks:
    return RepeaterAntifraudChecks()
