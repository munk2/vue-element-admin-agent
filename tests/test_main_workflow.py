"""Isolated tests for the simple workflow orchestrator."""

from __future__ import annotations

from argparse import Namespace
from pathlib import Path
from unittest.mock import Mock

from main import WorkflowServices, run_workflow
from modules.command_runner import CommandResult
from modules.diagnostic_reader import DiagnosticContext
from modules.error_collector import ErrorRecord
from modules.error_diagnoser import Diagnosis
from modules.patch_applier import PatchResult
from modules.readme_analyzer import ProjectInfo
from modules.repair_planner import RepairAction, RepairPlan
from modules.reporter import Reporter


def result(command: list[str], exit_code: int = 0) -> CommandResult:
    """Create a mocked command result."""
    return CommandResult(
        command=command,
        exit_code=exit_code,
        success=exit_code == 0,
    )


def arguments(tmp_path: Path, **overrides: object) -> Namespace:
    """Create workflow arguments rooted in a temporary directory."""
    values = {
        "readme": None,
        "readme_content": "# Vue\nnpm install\nnpm run dev\n9528",
        "repo_path": str(tmp_path / "repo"),
        "repo_url": None,
        "workspace": str(tmp_path / "workspace"),
        "image_name": "my-vue",
        "container_name": "my-vue-container",
        "port": 9528,
        "test_command": "npx jest tests/unit/utils/validate.spec.js",
        "max_repair_rounds": 3,
        "health_check_retries": 10,
        "health_check_interval": 5,
    }
    values.update(overrides)
    if values["repo_path"] is not None:
        Path(str(values["repo_path"])).mkdir(parents=True, exist_ok=True)
    return Namespace(**values)


def services(
    *,
    build_exit: int = 0,
    run_exit: int = 0,
    health_exit: int = 0,
    test_exit: int = 0,
) -> WorkflowServices:
    """Create fully mocked workflow collaborators."""
    analyzer = Mock()
    analyzer.analyze.return_value = ProjectInfo()
    generator = Mock()
    generator.generate.return_value = "FROM node:14-buster\n"

    docker = Mock()
    docker.build.return_value = result(["docker", "build"], build_exit)
    container = Mock()
    container.remove_existing.return_value = result(["docker", "rm"])
    container.run.return_value = result(["docker", "run"], run_exit)
    health = Mock()
    health.check.return_value = result(["curl"], health_exit)
    test_runner = Mock()
    test_runner.run.return_value = result(["docker", "exec"], test_exit)

    error = ErrorRecord(
        stage="build", command=["docker", "build"], exit_code=1,
        stdout="", stderr="failed", timed_out=False, success=False,
    )
    diagnosis = Diagnosis(
        "docker_build_failed", "build", "Build failed.",
        ("exit_code=1",), "Inspect build logs.",
    )
    context = DiagnosticContext("docker_build_failed", {}, ())
    plan = RepairPlan(
        "docker_build_failed", ("Dockerfile",),
        (RepairAction("Dockerfile", "Review the build step."),),
        "Build failed.",
    )

    collector = Mock()
    collector.collect.return_value = error
    diagnoser = Mock()
    diagnoser.diagnose.return_value = diagnosis
    reader = Mock()
    reader.read.return_value = context
    planner = Mock()
    planner.plan.return_value = plan
    patcher = Mock()
    patcher.apply.return_value = PatchResult(
        False, (), ("Dockerfile",), "Dry run."
    )

    return WorkflowServices(
        command_runner=Mock(),
        readme_analyzer=analyzer,
        dockerfile_generator=generator,
        docker_executor=docker,
        container_runner=container,
        health_checker=health,
        test_runner=test_runner,
        error_collector=collector,
        error_diagnoser=diagnoser,
        diagnostic_reader=reader,
        repair_planner=planner,
        patch_applier=patcher,
        reporter=Reporter(),
    )


def test_readme_content_is_analyzed_and_dockerfile_is_written(
    tmp_path: Path,
) -> None:
    args = arguments(tmp_path)
    mocked = services()

    report = run_workflow(args, mocked)

    mocked.readme_analyzer.analyze.assert_called_once_with(args.readme_content)
    dockerfile = Path(args.repo_path) / "Dockerfile"
    assert dockerfile.read_text(encoding="utf-8") == "FROM node:14-buster\n"
    assert report.success is True


def test_success_workflow_runs_all_stages_and_saves_report(tmp_path: Path) -> None:
    args = arguments(tmp_path)
    mocked = services()

    report = run_workflow(args, mocked)

    assert report.success is True
    mocked.docker_executor.build.assert_called_once()
    mocked.container_runner.remove_existing.assert_called_once_with("my-vue-container")
    mocked.container_runner.run.assert_called_once_with(
        "my-vue", "my-vue-container", 9528, 9528
    )
    mocked.health_checker.check.assert_called_once_with(
        "http://localhost:9528", retries=10, interval=5
    )
    mocked.test_runner.run.assert_called_once_with(
        "my-vue-container", "npx jest tests/unit/utils/validate.spec.js"
    )
    output = Path(args.workspace) / "reports" / "workflow_report.md"
    assert output.is_file()
    assert "**SUCCESS**" in output.read_text(encoding="utf-8")


def test_build_failure_enters_diagnosis_and_repair_planning(
    tmp_path: Path,
) -> None:
    args = arguments(tmp_path)
    mocked = services(build_exit=1)

    report = run_workflow(args, mocked)

    assert report.success is False
    mocked.error_collector.collect.assert_called_once()
    mocked.error_diagnoser.diagnose.assert_called_once()
    mocked.diagnostic_reader.read.assert_called_once()
    assert mocked.diagnostic_reader.read.call_args.kwargs["failure_confirmed"] is True
    mocked.repair_planner.plan.assert_called_once()
    mocked.patch_applier.apply.assert_called_once()
    assert mocked.patch_applier.apply.call_args.kwargs["dry_run"] is True
    mocked.container_runner.run.assert_not_called()


def test_nonzero_test_exit_code_is_never_reported_as_success(
    tmp_path: Path,
) -> None:
    args = arguments(tmp_path)
    mocked = services(test_exit=1)
    mocked.test_runner.run.return_value = CommandResult(
        command=["docker", "exec"], exit_code=1,
        stdout="PASS", success=True,
    )

    report = run_workflow(args, mocked)

    assert report.success is False
    assert report.test_success is False
    mocked.error_collector.collect.assert_called_once()


def test_repo_url_uses_mocked_git_clone(tmp_path: Path) -> None:
    args = arguments(
        tmp_path,
        repo_path=None,
        repo_url="https://example.com/acme/demo.git",
    )
    mocked = services()
    mocked.command_runner.run.return_value = result(["git", "clone"])

    report = run_workflow(args, mocked)

    expected_repo = Path(args.workspace).resolve() / "demo"
    mocked.command_runner.run.assert_called_once_with(
        ["git", "clone", args.repo_url, str(expected_repo)]
    )
    assert (expected_repo / "Dockerfile").is_file()
    assert report.success is True
