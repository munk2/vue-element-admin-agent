"""Generate final execution, diagnosis, repair, and test reports."""

from __future__ import annotations

from typing import Any


class Reporter:
    """Render success or failure reports from workflow context."""

    def generate_success(self, context: dict[str, Any]) -> str:
        """Return a successful final report."""
        raise NotImplementedError

    def generate_failure(self, context: dict[str, Any]) -> str:
        """Return a failed final report including remaining issues."""
        raise NotImplementedError

    def write(self, report_path: str, content: str) -> None:
        """Persist a generated report to the requested path."""
        raise NotImplementedError
