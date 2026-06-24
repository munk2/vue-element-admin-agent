"""Normalize command results produced by workflow stages."""

from __future__ import annotations

from dataclasses import dataclass

from modules.command_runner import CommandResult


@dataclass(frozen=True)
class ErrorRecord:
    """Store a normalized command result for one workflow stage."""

    stage: str
    command: list[str] | str
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool
    success: bool


ErrorInfo = ErrorRecord


class ErrorCollector:
    """Convert command results into uniform stage records."""

    def collect(self, stage: str, result: CommandResult) -> ErrorRecord:
        """Preserve all relevant command fields in a normalized record."""
        return ErrorRecord(
            stage=stage,
            command=result.command,
            exit_code=result.exit_code,
            stdout=result.stdout,
            stderr=result.stderr,
            timed_out=result.timed_out,
            success=result.success,
        )
