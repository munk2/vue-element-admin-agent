"""Plan small, explainable repairs from diagnoses and approved file content."""

from __future__ import annotations

from dataclasses import dataclass

from modules.error_diagnoser import Diagnosis


@dataclass(frozen=True)
class RepairAction:
    """Describe one proposed file change."""

    file_path: str
    action_type: str
    reason: str
    before: str | None = None
    after: str | None = None


class RepairPlanner:
    """Produce bounded repair actions without weakening or bypassing tests."""

    def plan(
        self,
        diagnosis: Diagnosis,
        diagnostic_files: dict[str, str],
    ) -> list[RepairAction]:
        """Return proposed repairs for the diagnosed failure."""
        raise NotImplementedError
