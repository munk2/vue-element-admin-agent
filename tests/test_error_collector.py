"""Tests for command-result error collection."""

from modules.command_runner import CommandResult
from modules.error_collector import ErrorCollector, ErrorRecord


def test_collects_failed_command_result() -> None:
    result = CommandResult(
        command=["docker", "build", "-t", "my-vue", "."],
        exit_code=1,
        stdout="build output",
        stderr="build error",
        success=False,
        timed_out=False,
    )

    record = ErrorCollector().collect("build", result)

    assert record == ErrorRecord(
        stage="build",
        command=result.command,
        exit_code=1,
        stdout="build output",
        stderr="build error",
        timed_out=False,
        success=False,
    )


def test_preserves_timeout_and_all_output_fields() -> None:
    result = CommandResult(
        command="slow command",
        exit_code=124,
        stdout="partial stdout",
        stderr="partial stderr",
        success=False,
        timed_out=True,
    )

    record = ErrorCollector().collect("health_check", result)

    assert record.command == "slow command"
    assert record.exit_code == 124
    assert record.stdout == "partial stdout"
    assert record.stderr == "partial stderr"
    assert record.timed_out is True
    assert record.success is False


def test_can_collect_successful_result() -> None:
    result = CommandResult(
        command=["curl", "-I", "http://localhost:9528"],
        exit_code=0,
        stdout="HTTP/1.1 200 OK",
        success=True,
    )

    record = ErrorCollector().collect("health_check", result)

    assert record.success is True
    assert record.exit_code == 0
