"""Classify collected errors and identify targeted diagnostic needs."""

from __future__ import annotations

from dataclasses import dataclass, field

from modules.error_collector import ErrorInfo


@dataclass(frozen=True)
class Diagnosis:
    """Describe an error classification and required diagnostic files."""

    error_type: str
    stage: str
    summary: str
    required_files: tuple[str, ...] = field(default_factory=tuple)


class ErrorDiagnoser:
    """Diagnose a failure without directly reading repository files."""

    def diagnose(self, error: ErrorInfo) -> Diagnosis:
        """Return a diagnosis and the minimum files required for follow-up."""
        raise NotImplementedError
