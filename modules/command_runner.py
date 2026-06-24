"""Provide a common interface for running external commands."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class CommandResult:
    """Represent the captured result of an external command."""

    command: tuple[str, ...]
    exit_code: int
    stdout: str = ""
    stderr: str = ""

    @property
    def success(self) -> bool:
        """Return whether the command completed with exit code zero."""
        return self.exit_code == 0


class CommandRunner:
    """Run commands and return structured results."""

    def run(
        self,
        command: Sequence[str],
        *,
        cwd: str | None = None,
        timeout: float | None = None,
    ) -> CommandResult:
        """Execute a command; implementation will be added later."""
        raise NotImplementedError
