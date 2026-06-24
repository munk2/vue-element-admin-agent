"""Tests for bounded repair retry control."""

from config import MAX_REPAIR_ROUNDS
from modules.retry_controller import RetryController


def test_retries_when_failed_and_below_limit() -> None:
    controller = RetryController(max_rounds=3)
    assert controller.should_retry(current_round=1, last_success=False) is True


def test_does_not_retry_after_success() -> None:
    controller = RetryController(max_rounds=3)
    assert controller.should_retry(current_round=1, last_success=True) is False


def test_does_not_retry_at_maximum_rounds() -> None:
    controller = RetryController(max_rounds=3)
    assert controller.should_retry(current_round=3, last_success=False) is False
    assert controller.should_retry(current_round=4, last_success=False) is False


def test_next_round_increments_by_one() -> None:
    assert RetryController().next_round(2) == 3


def test_default_maximum_comes_from_config() -> None:
    assert RetryController().max_rounds == MAX_REPAIR_ROUNDS
