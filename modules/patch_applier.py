"""Apply approved repair actions and record their resulting changes."""

from __future__ import annotations

from modules.repair_planner import RepairAction


class PatchApplier:
    """Apply bounded file patches within the target repository."""

    def apply(
        self,
        repo_path: str,
        actions: list[RepairAction],
    ) -> list[dict[str, str]]:
        """Apply repair actions and return change summaries."""
        raise NotImplementedError
