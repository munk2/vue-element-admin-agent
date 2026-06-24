"""Analyze README text without reading any other repository files."""

from __future__ import annotations

from typing import Any


class ReadmeAnalyzer:
    """Extract project hints exclusively from caller-provided README text."""

    def analyze(self, readme_text: str) -> dict[str, Any]:
        """Return inferred project metadata based only on README content."""
        raise NotImplementedError
