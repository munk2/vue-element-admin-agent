"""Define Docker image build operations and result collection."""

from __future__ import annotations

from os import PathLike

from modules.command_runner import CommandResult, CommandRunner


class DockerExecutor:
    """Build Docker images through an injectable command runner."""

    def __init__(self, command_runner: CommandRunner | None = None) -> None:
        """Initialize with an injectable command runner."""
        self.command_runner = command_runner or CommandRunner()

    def build(
        self,
        image_name: str,
        workdir: str | PathLike[str],
    ) -> CommandResult:
        """Build an image using workdir as the Docker build context."""
        command = ["docker", "build", "-t", image_name, "."]
        return self.command_runner.run(command, cwd=workdir)
