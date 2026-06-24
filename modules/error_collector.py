"""Normalize failures and logs produced by workflow stages."""

from __future__ import annotations

from dataclasses import dataclass

from modules.command_runner import CommandResult


@dataclass(frozen=True)
class ErrorInfo:
    """Describe a failure in a workflow stage."""

    stage: str
    error_type: str
    summary: str
    result: CommandResult


class ErrorCollector:
    """Convert unsuccessful command results into structured errors."""

    def collect(
        self,
        stage: str,
        result: CommandResult,
        *,
        error_type: str = "UnknownError",
    ) -> ErrorInfo:
        """Create a structured error record for a failed stage."""
        raise NotImplementedError
