"""Define execution of the required test command inside a container."""

from __future__ import annotations

from modules.command_runner import CommandResult


class TestRunner:
    """Run tests in a container and preserve the real command exit code."""

    def run(self, container_name: str, test_command: str) -> CommandResult:
        """Execute the configured test command inside the container."""
        raise NotImplementedError
