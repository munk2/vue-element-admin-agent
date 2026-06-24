"""Define lifecycle operations for the agent-managed Docker container."""

from __future__ import annotations

from modules.command_runner import CommandResult, CommandRunner


class ContainerRunner:
    """Run and inspect Docker containers through an injected runner."""

    def __init__(self, command_runner: CommandRunner | None = None) -> None:
        """Initialize with an injectable command runner."""
        self.command_runner = command_runner or CommandRunner()

    def remove_existing(self, container_name: str) -> CommandResult:
        """Force-remove an existing named container."""
        return self.command_runner.run(["docker", "rm", "-f", container_name])

    def run(
        self,
        image_name: str,
        container_name: str,
        host_port: int,
        container_port: int,
    ) -> CommandResult:
        """Start a detached container with the requested port mapping."""
        command = [
            "docker",
            "run",
            "-d",
            "-p",
            f"{host_port}:{container_port}",
            "--name",
            container_name,
            image_name,
        ]
        return self.command_runner.run(command)

    def ps(self, container_name: str) -> CommandResult:
        """List a named container when it is currently running."""
        command = [
            "docker",
            "ps",
            "--filter",
            f"name={container_name}",
            "--filter",
            "status=running",
        ]
        return self.command_runner.run(command)

    def logs(self, container_name: str) -> CommandResult:
        """Return captured logs for the named container."""
        return self.command_runner.run(["docker", "logs", container_name])
