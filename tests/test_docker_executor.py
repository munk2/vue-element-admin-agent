"""Unit tests for Docker image command construction."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

from modules.command_runner import CommandResult
from modules.docker_executor import DockerExecutor


def successful_result(command: list[str]) -> CommandResult:
    """Create a successful mocked command result."""
    return CommandResult(command=command, exit_code=0, success=True)


def test_build_uses_expected_command_and_workdir(tmp_path: Path) -> None:
    """Docker build should use the requested tag and build context cwd."""
    command = ["docker", "build", "-t", "my-vue", "."]
    runner = Mock()
    runner.run.return_value = successful_result(command)

    result = DockerExecutor(runner).build("my-vue", tmp_path)

    runner.run.assert_called_once_with(command, cwd=tmp_path)
    assert result is runner.run.return_value


def test_build_preserves_custom_image_name(tmp_path: Path) -> None:
    """The supplied image name should be passed directly to Docker."""
    command = ["docker", "build", "-t", "custom-image", "."]
    runner = Mock()
    runner.run.return_value = successful_result(command)

    DockerExecutor(runner).build("custom-image", tmp_path)

    runner.run.assert_called_once_with(command, cwd=tmp_path)
