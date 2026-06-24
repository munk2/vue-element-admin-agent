"""Unit tests for Docker container command construction."""

from __future__ import annotations

from unittest.mock import Mock

from modules.command_runner import CommandResult
from modules.container_runner import ContainerRunner


def successful_result(command: list[str]) -> CommandResult:
    """Create a successful mocked command result."""
    return CommandResult(command=command, exit_code=0, success=True)


def test_remove_existing_uses_force_remove_command() -> None:
    """Existing containers should be removed by name with force enabled."""
    command = ["docker", "rm", "-f", "my-vue-container"]
    runner = Mock()
    runner.run.return_value = successful_result(command)

    result = ContainerRunner(runner).remove_existing("my-vue-container")

    runner.run.assert_called_once_with(command)
    assert result is runner.run.return_value


def test_run_uses_expected_image_container_and_port_mapping() -> None:
    """Container startup should preserve all deployment identifiers."""
    command = [
        "docker",
        "run",
        "-d",
        "-p",
        "9528:9528",
        "--name",
        "my-vue-container",
        "my-vue",
    ]
    runner = Mock()
    runner.run.return_value = successful_result(command)

    result = ContainerRunner(runner).run(
        "my-vue", "my-vue-container", 9528, 9528
    )

    runner.run.assert_called_once_with(command)
    assert result is runner.run.return_value


def test_ps_filters_by_name_and_running_status() -> None:
    """Container inspection should request the named running container."""
    command = [
        "docker",
        "ps",
        "--filter",
        "name=my-vue-container",
        "--filter",
        "status=running",
    ]
    runner = Mock()
    runner.run.return_value = successful_result(command)

    ContainerRunner(runner).ps("my-vue-container")

    runner.run.assert_called_once_with(command)


def test_logs_uses_expected_container_name() -> None:
    """Container logs should be requested for the supplied container."""
    command = ["docker", "logs", "my-vue-container"]
    runner = Mock()
    runner.run.return_value = successful_result(command)

    result = ContainerRunner(runner).logs("my-vue-container")

    runner.run.assert_called_once_with(command)
    assert result is runner.run.return_value
