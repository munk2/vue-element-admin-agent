"""Tests for non-mutating repair plan generation."""

from pathlib import Path

from modules.diagnostic_reader import DiagnosticContext
from modules.error_diagnoser import Diagnosis
from modules.repair_planner import RepairPlanner


def diagnosis(error_type: str) -> Diagnosis:
    return Diagnosis(error_type, "stage", "message", (), "suggestion")


def context(error_type: str) -> DiagnosticContext:
    return DiagnosticContext(error_type, {}, ())


def test_dependency_failure_generates_install_plan() -> None:
    plan = RepairPlanner().plan(
        diagnosis("dependency_install_failed"), context("dependency_install_failed")
    )

    assert "Dockerfile" in plan.target_files
    assert any("legacy-peer-deps" in action.action for action in plan.actions)


def test_node_sass_failure_generates_node_image_plan() -> None:
    plan = RepairPlanner().plan(
        diagnosis("node_sass_failed"), context("node_sass_failed")
    )

    assert any("node:14-buster" in action.action for action in plan.actions)
    assert any("avoid Alpine" in action.action for action in plan.actions)


def test_health_failure_generates_host_and_port_plan() -> None:
    plan = RepairPlanner().plan(
        diagnosis("health_check_failed"), context("health_check_failed")
    )

    actions = " ".join(action.action for action in plan.actions)
    assert "HOST=0.0.0.0" in actions
    assert "PORT=9528" in actions
    assert "startup command" in actions


def test_jest_failure_targets_test_and_source() -> None:
    plan = RepairPlanner().plan(
        diagnosis("jest_test_failed"), context("jest_test_failed")
    )

    assert "tests/unit/utils/validate.spec.js" in plan.target_files
    assert "src/utils/validate.js" in plan.target_files
    assert any("do not weaken tests" in action.action for action in plan.actions)


def test_planner_does_not_modify_files(tmp_path: Path) -> None:
    target = tmp_path / "package.json"
    target.write_text('{"unchanged": true}', encoding="utf-8")
    diagnostic_context = DiagnosticContext(
        "dependency_install_failed",
        {"package.json": target.read_text(encoding="utf-8")},
        (),
    )

    RepairPlanner().plan(
        diagnosis("dependency_install_failed"), diagnostic_context
    )

    assert target.read_text(encoding="utf-8") == '{"unchanged": true}'
