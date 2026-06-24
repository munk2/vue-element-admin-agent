"""Safely evaluate repair plans before future patch implementation."""

from __future__ import annotations

from dataclasses import dataclass

from modules.repair_planner import RepairPlan


PROTECTED_TEST_FILE = "tests/unit/utils/validate.spec.js"
FORBIDDEN_ACTION_TERMS = (
    "delete test", "remove test", "skip test", "skip jest",
    "disable test", "weaken test", "fake test", "forge test",
    "伪造", "跳过测试", "弱化测试",
)


@dataclass(frozen=True)
class PatchResult:
    """Describe whether a repair plan changed any files."""

    applied: bool
    changed_files: tuple[str, ...]
    skipped_files: tuple[str, ...]
    message: str


class PatchApplier:
    """Conservatively evaluate plans without guessing file edits."""

    def apply(
        self,
        repo_path: str,
        plan: RepairPlan,
        *,
        dry_run: bool = True,
    ) -> PatchResult:
        """Evaluate a repair plan and return a safe structured result.

        Current RepairAction objects contain recommendations rather than exact
        patches. This implementation therefore never infers or writes edits.
        """
        if not isinstance(plan, RepairPlan):
            raise TypeError("plan must be a RepairPlan")
        if not isinstance(repo_path, str):
            raise TypeError("repo_path must be a string")

        skipped = tuple(dict.fromkeys(plan.target_files))

        if self._attempts_test_weakening(plan):
            return PatchResult(
                applied=False,
                changed_files=(),
                skipped_files=skipped,
                message=(
                    "Repair plan rejected: protected tests cannot be modified "
                    "to weaken, skip, or falsify test results."
                ),
            )

        if dry_run:
            return PatchResult(
                applied=False,
                changed_files=(),
                skipped_files=skipped,
                message="Dry run completed; no files were modified.",
            )

        return PatchResult(
            applied=False,
            changed_files=(),
            skipped_files=skipped,
            message=(
                "Repair plan contains advisory actions only; exact verified "
                "patch data is required before files can be changed."
            ),
        )

    @staticmethod
    def _attempts_test_weakening(plan: RepairPlan) -> bool:
        """Return whether a plan attempts to weaken or bypass protected tests."""
        targets_test = any(
            PROTECTED_TEST_FILE in target.replace("\\", "/")
            for target in plan.target_files
        ) or any(
            PROTECTED_TEST_FILE in action.target.replace("\\", "/")
            for action in plan.actions
        )
        action_text = " ".join(action.action.lower() for action in plan.actions)
        forbidden = any(term in action_text for term in FORBIDDEN_ACTION_TERMS)
        return targets_test and forbidden
