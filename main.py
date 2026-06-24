"""Command-line entry point and simple workflow orchestration."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from config import (
    CONTAINER_NAME,
    DEFAULT_PORT,
    HEALTH_CHECK_INTERVAL,
    HEALTH_CHECK_RETRIES,
    IMAGE_NAME,
    MAX_REPAIR_ROUNDS,
    TEST_COMMAND,
)
from modules.command_runner import CommandResult, CommandRunner
from modules.container_runner import ContainerRunner
from modules.diagnostic_reader import DiagnosticReader
from modules.docker_executor import DockerExecutor
from modules.dockerfile_generator import DockerfileGenerator
from modules.error_collector import ErrorCollector
from modules.error_diagnoser import ErrorDiagnoser
from modules.health_checker import HealthChecker
from modules.patch_applier import PatchApplier
from modules.readme_analyzer import ReadmeAnalyzer
from modules.repair_planner import RepairPlanner
from modules.reporter import Reporter, WorkflowReport
from modules.test_runner import TestRunner


@dataclass
class WorkflowServices:
    """Hold injectable workflow collaborators for isolated testing."""

    command_runner: Any
    readme_analyzer: Any
    dockerfile_generator: Any
    docker_executor: Any
    container_runner: Any
    health_checker: Any
    test_runner: Any
    error_collector: Any
    error_diagnoser: Any
    diagnostic_reader: Any
    repair_planner: Any
    patch_applier: Any
    reporter: Any


def build_parser() -> argparse.ArgumentParser:
    """Create the supported command-line parser."""
    parser = argparse.ArgumentParser(
        description="Generate, deploy, diagnose, and report on a Vue project."
    )
    readme_group = parser.add_mutually_exclusive_group(required=True)
    readme_group.add_argument("--readme", help="Path to the README input file.")
    readme_group.add_argument("--readme-content", help="README text supplied directly.")
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--repo-path", help="Local Docker build context path.")
    source_group.add_argument("--repo-url", help="Repository URL to clone.")
    parser.add_argument("--workspace", default=".", help="Agent workspace directory.")
    parser.add_argument("--image-name", default=IMAGE_NAME)
    parser.add_argument("--container-name", default=CONTAINER_NAME)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--test-command", default=TEST_COMMAND)
    parser.add_argument("--max-repair-rounds", type=int, default=MAX_REPAIR_ROUNDS)
    parser.add_argument("--health-check-retries", type=int, default=HEALTH_CHECK_RETRIES)
    parser.add_argument(
        "--health-check-interval", type=float, default=HEALTH_CHECK_INTERVAL
    )
    return parser


def create_services() -> WorkflowServices:
    """Create production workflow services sharing one command runner."""
    command_runner = CommandRunner()
    return WorkflowServices(
        command_runner=command_runner,
        readme_analyzer=ReadmeAnalyzer(),
        dockerfile_generator=DockerfileGenerator(),
        docker_executor=DockerExecutor(command_runner),
        container_runner=ContainerRunner(command_runner),
        health_checker=HealthChecker(command_runner),
        test_runner=TestRunner(command_runner),
        error_collector=ErrorCollector(),
        error_diagnoser=ErrorDiagnoser(),
        diagnostic_reader=DiagnosticReader(),
        repair_planner=RepairPlanner(),
        patch_applier=PatchApplier(),
        reporter=Reporter(),
    )


def run_workflow(
    args: argparse.Namespace,
    services: WorkflowServices | None = None,
) -> WorkflowReport:
    """Execute the simple README-to-test workflow and save its report."""
    services = services or create_services()
    workspace = Path(args.workspace).resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    report_path = workspace / "reports" / "workflow_report.md"

    repo_path, source_error = _resolve_repository(args, workspace, services)
    if source_error is not None:
        report = _failure_report(
            args, repo_path, "clone", source_error, {}, services
        )
        services.reporter.save_markdown(report, report_path)
        return report
    repo_path.mkdir(parents=True, exist_ok=True)

    readme_text = _read_readme(args, repo_path)
    project_info = services.readme_analyzer.analyze(readme_text)
    dockerfile_content = services.dockerfile_generator.generate(project_info)
    dockerfile_path = repo_path / "Dockerfile"
    dockerfile_path.write_text(dockerfile_content, encoding="utf-8")

    statuses = {
        "build": False,
        "container": False,
        "health_check": False,
        "test": False,
    }

    build_result = services.docker_executor.build(args.image_name, repo_path)
    statuses["build"] = _passed(build_result)
    if not statuses["build"]:
        return _save_failure(
            args, repo_path, "build", build_result, statuses, services, report_path
        )

    services.container_runner.remove_existing(args.container_name)
    run_result = services.container_runner.run(
        args.image_name, args.container_name, args.port, args.port
    )
    statuses["container"] = _passed(run_result)
    if not statuses["container"]:
        return _save_failure(
            args, repo_path, "container", run_result, statuses, services, report_path
        )

    service_url = f"http://localhost:{args.port}"
    health_result = services.health_checker.check(
        service_url,
        retries=args.health_check_retries,
        interval=args.health_check_interval,
    )
    statuses["health_check"] = _passed(health_result)
    if not statuses["health_check"]:
        return _save_failure(
            args, repo_path, "health_check", health_result,
            statuses, services, report_path,
        )

    test_result = services.test_runner.run(args.container_name, args.test_command)
    statuses["test"] = _passed(test_result)
    if not statuses["test"]:
        return _save_failure(
            args, repo_path, "test", test_result, statuses, services, report_path
        )

    report = WorkflowReport(
        success=True,
        image_name=args.image_name,
        container_name=args.container_name,
        service_url=service_url,
        dockerfile_path=str(dockerfile_path),
        build_success=True,
        container_success=True,
        health_success=True,
        test_success=True,
        test_command=args.test_command,
    )
    services.reporter.save_markdown(report, report_path)
    return report


def _resolve_repository(
    args: argparse.Namespace,
    workspace: Path,
    services: WorkflowServices,
) -> tuple[Path, CommandResult | None]:
    """Return a local repository path, cloning only when requested."""
    if args.repo_path:
        return Path(args.repo_path).resolve(), None

    repo_path = workspace / _repository_name(args.repo_url)
    clone_result = services.command_runner.run(
        ["git", "clone", args.repo_url, str(repo_path)]
    )
    return repo_path, None if _passed(clone_result) else clone_result


def _repository_name(repo_url: str) -> str:
    """Derive a safe local directory name from a repository URL."""
    name = Path(urlparse(repo_url).path).name.removesuffix(".git")
    return name or "repository"


def _read_readme(args: argparse.Namespace, repo_path: Path) -> str:
    """Read only the explicitly supplied README input."""
    if args.readme_content is not None:
        return args.readme_content
    readme_path = Path(args.readme)
    if not readme_path.is_absolute() and not readme_path.is_file():
        readme_path = repo_path / readme_path
    return readme_path.read_text(encoding="utf-8")


def _passed(result: CommandResult) -> bool:
    """Use exit code as the authoritative command success signal."""
    return result.exit_code == 0 and not result.timed_out


def _save_failure(
    args: argparse.Namespace,
    repo_path: Path,
    stage: str,
    result: CommandResult,
    statuses: dict[str, bool],
    services: WorkflowServices,
    report_path: Path,
) -> WorkflowReport:
    """Diagnose one failed stage, save its report, and return it."""
    report = _failure_report(args, repo_path, stage, result, statuses, services)
    services.reporter.save_markdown(report, report_path)
    return report


def _failure_report(
    args: argparse.Namespace,
    repo_path: Path,
    stage: str,
    result: CommandResult,
    statuses: dict[str, bool],
    services: WorkflowServices,
) -> WorkflowReport:
    """Run the failure-only diagnostic and dry-run repair planning chain."""
    error = services.error_collector.collect(stage, result)
    diagnosis = services.error_diagnoser.diagnose(error)
    context = services.diagnostic_reader.read(
        str(repo_path), diagnosis, failure_confirmed=True
    )
    repair_plan = services.repair_planner.plan(diagnosis, context)
    patch_result = services.patch_applier.apply(
        str(repo_path), repair_plan, dry_run=True
    )

    return WorkflowReport(
        success=False,
        image_name=args.image_name,
        container_name=args.container_name,
        service_url=f"http://localhost:{args.port}",
        dockerfile_path=str(repo_path / "Dockerfile"),
        build_success=statuses.get("build", False),
        container_success=statuses.get("container", False),
        health_success=statuses.get("health_check", False),
        test_success=statuses.get("test", False),
        test_command=args.test_command,
        errors=[error],
        diagnoses=[diagnosis],
        repair_plans=[repair_plan, patch_result],
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Parse arguments, execute the workflow, and return a process code."""
    args = build_parser().parse_args(argv)
    return 0 if run_workflow(args).success else 1


if __name__ == "__main__":
    raise SystemExit(main())
