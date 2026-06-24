"""Read approved repository files only after a workflow failure."""

from __future__ import annotations

from collections.abc import Iterable


class DiagnosticReader:
    """Enforce failure-gated, allowlisted access to diagnostic files."""

    def read_required_files(
        self,
        repo_path: str,
        required_files: Iterable[str],
        *,
        failure_confirmed: bool,
    ) -> dict[str, str]:
        """Read approved files after failure; first-stage use is forbidden."""
        raise NotImplementedError
