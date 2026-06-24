"""Unit tests for containerized test command execution."""

from __future__ import annotations

from unittest.mock import Mock

from modules.command_runner import CommandResult
from modules.test_runner import TestRunner


COMMAND = [
    "docker",
    "exec",
    "my-vue-container",
    "npx",
    "jest",
    "tests/unit/utils/validate.spec.js",
]


def test_generates_expected_docker_exec_command() -> None:
    """The configured test should execute inside the named container."""
    runner = Mock()
    runner.run.return_value = CommandResult(
        command=COMMAND,
        exit_code=0,
        success=True,
    )

    TestRunner(runner).run(
        "my-vue-container",
        "npx jest tests/unit/utils/validate.spec.js",
    )

    runner.run.assert_called_once_with(COMMAND)


def test_zero_exit_code_is_success_even_when_output_says_fail() -> None:
    """Exit code zero is authoritative over auxiliary FAIL text."""
    runner = Mock()
    runner.run.return_value = CommandResult(
        command=COMMAND,
        exit_code=0,
        stdout="FAIL text is only auxiliary",
        success=False,
    )

    actual = TestRunner(runner).run()

    assert actual.exit_code == 0
    assert actual.success is True


def test_nonzero_exit_code_is_failure_even_when_output_says_pass() -> None:
    """A non-zero exit is failure even when stdout contains PASS."""
    runner = Mock()
    runner.run.return_value = CommandResult(
        command=COMMAND,
        exit_code=1,
        stdout="PASS text is only auxiliary",
        success=True,
    )

    actual = TestRunner(runner).run()

    assert actual.exit_code == 1
    assert actual.success is False
