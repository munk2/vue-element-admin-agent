"""Tests for conservative, non-mutating patch evaluation."""

from pathlib import Path

from modules.patch_applier import PatchApplier, PatchResult
from modules.repair_planner import RepairAction, RepairPlan


def plan(
    *,
    targets: tuple[str, ...] = ("Dockerfile",),
    action: str = "Use npm install --legacy-peer-deps.",
) -> RepairPlan:
    return RepairPlan(
        error_type="dependency_install_failed",
        target_files=targets,
        actions=(RepairAction(targets[0], action),),
        rationale="A conservative recommendation.",
    )


def test_dry_run_does_not_modify_files(tmp_path: Path) -> None:
    target = tmp_path / "Dockerfile"
    original = "FROM node:14-buster\n"
    target.write_text(original, encoding="utf-8")

    result = PatchApplier().apply(str(tmp_path), plan(), dry_run=True)

    assert target.read_text(encoding="utf-8") == original
    assert result.applied is False
    assert result.changed_files == ()


def test_apply_returns_patch_result(tmp_path: Path) -> None:
    result = PatchApplier().apply(str(tmp_path), plan())

    assert isinstance(result, PatchResult)
    assert result.skipped_files == ("Dockerfile",)
    assert result.message


def test_rejects_plan_that_weakens_protected_test(tmp_path: Path) -> None:
    test_file = tmp_path / "tests/unit/utils/validate.spec.js"
    test_file.parent.mkdir(parents=True)
    original = "describe('validation', () => {});\n"
    test_file.write_text(original, encoding="utf-8")
    unsafe_plan = RepairPlan(
        error_type="jest_test_failed",
        target_files=("tests/unit/utils/validate.spec.js",),
        actions=(
            RepairAction(
                "tests/unit/utils/validate.spec.js",
                "Skip test and weaken test assertions.",
            ),
        ),
        rationale="Unsafe request.",
    )

    result = PatchApplier().apply(str(tmp_path), unsafe_plan, dry_run=False)

    assert result.applied is False
    assert result.changed_files == ()
    assert "rejected" in result.message.lower()
    assert test_file.read_text(encoding="utf-8") == original


def test_advisory_plan_is_safely_skipped(tmp_path: Path) -> None:
    result = PatchApplier().apply(
        str(tmp_path),
        plan(action="Review the Dockerfile installation command."),
        dry_run=False,
    )

    assert result.applied is False
    assert result.changed_files == ()
    assert result.skipped_files == ("Dockerfile",)
    assert "advisory" in result.message.lower()
