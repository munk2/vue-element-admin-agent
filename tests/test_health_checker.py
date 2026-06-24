"""Unit tests for polling-based service health checks."""

from __future__ import annotations

from unittest.mock import Mock, call, patch

from modules.command_runner import CommandResult
from modules.health_checker import HealthChecker


URL = "http://localhost:9528"
COMMAND = ["curl", "-I", URL]


def result(exit_code: int) -> CommandResult:
    """Create a mocked curl result."""
    return CommandResult(
        command=COMMAND,
        exit_code=exit_code,
        success=exit_code == 0,
    )


@patch("modules.health_checker.time.sleep")
def test_first_attempt_success_does_not_sleep(mock_sleep: Mock) -> None:
    """A successful first curl should return immediately."""
    runner = Mock()
    runner.run.return_value = result(0)

    actual = HealthChecker(runner).check(URL, retries=10, interval=5)

    runner.run.assert_called_once_with(COMMAND)
    mock_sleep.assert_not_called()
    assert actual.exit_code == 0


@patch("modules.health_checker.time.sleep")
def test_multiple_failures_then_success(mock_sleep: Mock) -> None:
    """Polling should continue until the first successful curl."""
    runner = Mock()
    runner.run.side_effect = [result(1), result(1), result(0)]

    actual = HealthChecker(runner).check(URL, retries=10, interval=5)

    assert runner.run.call_args_list == [call(COMMAND)] * 3
    assert mock_sleep.call_args_list == [call(5), call(5)]
    assert actual.exit_code == 0


@patch("modules.health_checker.time.sleep")
def test_all_attempts_fail_returns_last_result(mock_sleep: Mock) -> None:
    """Exhausted polling should return the final failed curl result."""
    failures = [result(1), result(2), result(3)]
    runner = Mock()
    runner.run.side_effect = failures

    actual = HealthChecker(runner).check(URL, retries=3, interval=2)

    assert runner.run.call_args_list == [call(COMMAND)] * 3
    assert mock_sleep.call_args_list == [call(2), call(2)]
    assert actual is failures[-1]


@patch("modules.health_checker.time.sleep")
def test_uses_supplied_url_retries_and_interval(mock_sleep: Mock) -> None:
    """URL, retry count, and interval should control polling exactly."""
    custom_url = "http://example.invalid:8080"
    custom_command = ["curl", "-I", custom_url]
    runner = Mock()
    runner.run.side_effect = [
        CommandResult(command=custom_command, exit_code=1),
        CommandResult(command=custom_command, exit_code=1),
    ]

    HealthChecker(runner).check(custom_url, retries=2, interval=0.25)

    assert runner.run.call_args_list == [call(custom_command)] * 2
    mock_sleep.assert_called_once_with(0.25)
