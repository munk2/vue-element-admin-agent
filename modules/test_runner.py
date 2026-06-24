"""Define execution of the required test command inside a container."""

from __future__ import annotations

import shlex

from config import CONTAINER_NAME, TEST_COMMAND
from modules.command_runner import CommandResult, CommandRunner


class TestRunner:
    """Run tests in a container and use the real exit code as authority."""

    __test__ = False

    def __init__(self, command_runner: CommandRunner | None = None) -> None:
        """Initialize with an injectable command runner."""
        self.command_runner = command_runner or CommandRunner()

    def run(
        self,
        container_name: str = CONTAINER_NAME,
        test_command: str = TEST_COMMAND,
    ) -> CommandResult:
        """Execute the configured test command inside the container."""
        command = ["docker", "exec", container_name, *shlex.split(test_command)]
        result = self.command_runner.run(command)

        return CommandResult(
            command=result.command,
            exit_code=result.exit_code,
            stdout=result.stdout,
            stderr=result.stderr,
            success=result.exit_code == 0,
            timed_out=result.timed_out,
        )
