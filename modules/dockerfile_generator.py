"""Generate an initial Dockerfile solely from README analysis results."""

from __future__ import annotations

from typing import Any


class DockerfileGenerator:
    """Render Dockerfile content without accessing repository project files."""

    def generate(self, readme_info: dict[str, Any]) -> str:
        """Return initial Dockerfile text from README-derived metadata."""
        raise NotImplementedError
