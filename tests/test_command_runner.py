"""Unit tests for safe subprocess command execution."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from modules.command_runner import CommandRunner


def python_command(source: str) -> list[str]:
    """Build a safe command using the current Python interpreter."""
    return [sys.executable, "-c", source]


def test_successful_list_command() -> None:
    """A zero exit code should produce a successful result."""
    command = python_command("raise SystemExit(0)")

    result = CommandRunner().run(command)

    assert result.command == command
    assert result.exit_code == 0
    assert result.success is True
    assert result.timed_out is False


def test_failed_command_returns_result() -> None:
    """A non-zero exit must be captured rather than raised."""
    result = CommandRunner().run(python_command("raise SystemExit(7)"))

    assert result.exit_code == 7
    assert result.success is False
    assert result.timed_out is False


def test_captures_stdout() -> None:
    """Standard output should be available on the result."""
    result = CommandRunner().run(python_command("print('hello stdout')"))

    assert result.stdout.strip() == "hello stdout"
    assert result.stderr == ""


def test_captures_stderr() -> None:
    """Standard error should be available on the result."""
    result = CommandRunner().run(
        python_command("import sys; print('hello stderr', file=sys.stderr)")
    )

    assert result.stderr.strip() == "hello stderr"
    assert result.stdout == ""


def test_uses_requested_working_directory(tmp_path: Path) -> None:
    """The child process should run from the supplied cwd."""
    result = CommandRunner().run(
        python_command("import os; print(os.getcwd())"),
        cwd=tmp_path,
    )

    assert Path(result.stdout.strip()).resolve() == tmp_path.resolve()
    assert result.success is True


def test_timeout_returns_timed_out_result() -> None:
    """A timeout should return a non-zero structured result."""
    result = CommandRunner().run(
        python_command("import time; time.sleep(2)"),
        timeout=0.05,
    )

    assert result.exit_code != 0
    assert result.success is False
    assert result.timed_out is True


def test_accepts_string_command_with_explicit_shell() -> None:
    """String commands should work when shell execution is requested."""
    command = "echo hello shell" if os.name == "nt" else "printf 'hello shell'"

    result = CommandRunner().run(command, shell=True)

    assert result.command == command
    assert result.stdout.strip() == "hello shell"
    assert result.success is True


def test_missing_executable_returns_failure_result() -> None:
    """An OS launch failure should also be represented without escaping."""
    result = CommandRunner().run(
        ["command-runner-executable-that-does-not-exist"]
    )

    assert result.exit_code != 0
    assert result.success is False
    assert result.timed_out is False
    assert result.stderr


def test_subprocess_called_process_error_is_not_used(monkeypatch) -> None:
    """The runner must call subprocess with check disabled."""
    real_run = subprocess.run
    observed: dict[str, object] = {}

    def recording_run(*args, **kwargs):
        observed["check"] = kwargs.get("check")
        return real_run(*args, **kwargs)

    monkeypatch.setattr(subprocess, "run", recording_run)
    result = CommandRunner().run(python_command("raise SystemExit(3)"))

    assert observed["check"] is False
    assert result.exit_code == 3
