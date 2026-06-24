"""Define lifecycle operations for the agent-managed Docker container."""

from __future__ import annotations

from modules.command_runner import CommandResult


class ContainerRunner:
    """Start, remove, inspect, and read logs from a Docker container."""

    def remove(self, container_name: str) -> CommandResult:
        """Remove an existing container if present."""
        raise NotImplementedError

    def run(
        self,
        image_name: str,
        container_name: str,
        host_port: int,
        container_port: int,
    ) -> CommandResult:
        """Start a detached container with the requested port mapping."""
        raise NotImplementedError

    def status(self, container_name: str) -> CommandResult:
        """Return the current container status."""
        raise NotImplementedError

    def logs(self, container_name: str) -> CommandResult:
        """Return captured container logs."""
        raise NotImplementedError
