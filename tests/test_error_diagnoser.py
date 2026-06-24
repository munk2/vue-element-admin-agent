"""Tests for rule-based error diagnosis."""

import pytest

from modules.error_collector import ErrorRecord
from modules.error_diagnoser import ErrorDiagnoser


def record(
    stage: str = "build",
    *,
    stdout: str = "",
    stderr: str = "",
    exit_code: int = 1,
    timed_out: bool = False,
) -> ErrorRecord:
    return ErrorRecord(
        stage=stage,
        command=["example"],
        exit_code=exit_code,
        stdout=stdout,
        stderr=stderr,
        timed_out=timed_out,
        success=exit_code == 0 and not timed_out,
    )


@pytest.mark.parametrize(
    "text",
    ["npm ERR! ERESOLVE unable to resolve", "Conflicting peer dependency"],
)
def test_classifies_dependency_install_errors(text: str) -> None:
    diagnosis = ErrorDiagnoser().diagnose(record(stderr=text))
    assert diagnosis.error_type == "dependency_install_failed"


@pytest.mark.parametrize(
    "text",
    ["node-sass build failed", "node-gyp GYP ERR! configure error"],
)
def test_classifies_node_sass_errors(text: str) -> None:
    diagnosis = ErrorDiagnoser().diagnose(record(stderr=text))
    assert diagnosis.error_type == "node_sass_failed"


def test_classifies_node_version_incompatibility() -> None:
    diagnosis = ErrorDiagnoser().diagnose(
        record(stderr="Unsupported engine: incompatible Node version")
    )
    assert diagnosis.error_type == "node_version_incompatible"


@pytest.mark.parametrize(
    "text",
    ["address already in use", "Bind failed: port is already allocated"],
)
def test_classifies_port_bind_errors(text: str) -> None:
    diagnosis = ErrorDiagnoser().diagnose(record("run", stderr=text))
    assert diagnosis.error_type == "port_bind_failed"


def test_classifies_health_check_failure() -> None:
    diagnosis = ErrorDiagnoser().diagnose(
        record("health_check", stderr="connection refused")
    )
    assert diagnosis.error_type == "health_check_failed"


def test_classifies_jest_failure_by_exit_code() -> None:
    diagnosis = ErrorDiagnoser().diagnose(
        record("test", stdout="PASS text is not authoritative", exit_code=2)
    )
    assert diagnosis.error_type == "jest_test_failed"


def test_classifies_timeout_first() -> None:
    diagnosis = ErrorDiagnoser().diagnose(
        record("health_check", stderr="connection refused", timed_out=True)
    )
    assert diagnosis.error_type == "command_timeout"


def test_build_falls_back_to_docker_build_failed() -> None:
    diagnosis = ErrorDiagnoser().diagnose(record("build", stderr="syntax error"))
    assert diagnosis.error_type == "docker_build_failed"


def test_container_falls_back_to_container_run_failed() -> None:
    diagnosis = ErrorDiagnoser().diagnose(record("container", stderr="exited"))
    assert diagnosis.error_type == "container_run_failed"


def test_unknown_error_from_raw_text() -> None:
    diagnosis = ErrorDiagnoser().diagnose("something unusual happened")

    assert diagnosis.error_type == "unknown_error"
    assert diagnosis.stage == "unknown"
    assert diagnosis.evidence
    assert diagnosis.suggested_action
