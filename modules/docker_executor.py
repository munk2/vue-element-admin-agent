"""Define Docker image build operations and result collection."""

from __future__ import annotations

from modules.command_runner import CommandResult


class DockerExecutor:
    """Build and inspect Docker images through an injected command runner."""

    def build(self, repo_path: str, image_name: str) -> CommandResult:
        """Build a Docker image from the supplied repository context."""
        raise NotImplementedError

    def image_exists(self, image_name: str) -> CommandResult:
        """Check whether a named Docker image exists."""
        raise NotImplementedError
