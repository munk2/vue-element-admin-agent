"""Provide a common interface for running external commands."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from os import PathLike
from typing import TypeAlias


Command: TypeAlias = list[str] | str


@dataclass(frozen=True)
class CommandResult:
    """Represent the captured result of an external command."""

    command: Command
    exit_code: int
    stdout: str = ""
    stderr: str = ""
    success: bool = False
    timed_out: bool = False


class CommandRunner:
    """Execute local commands and always return a structured result."""

    def run(
        self,
        command: Command,
        cwd: str | PathLike[str] | None = None,
        timeout: float | None = None,
        shell: bool = False,
    ) -> CommandResult:
        """Execute a command while capturing output and failure information.

        Non-zero command exits are returned normally instead of raising
        subprocess.CalledProcessError. A timed-out command returns exit code
        124, success=False, and timed_out=True.
        """
        if not isinstance(command, (str, list)):
            raise TypeError("command must be a string or list of strings")
        if isinstance(command, list) and not all(
            isinstance(part, str) for part in command
        ):
            raise TypeError("command list must contain only strings")

        recorded_command: Command = (
            command if isinstance(command, str) else list(command)
        )

        try:
            completed = subprocess.run(
                command,
                cwd=cwd,
                timeout=timeout,
                shell=shell,
                capture_output=True,
                text=True,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            return CommandResult(
                command=recorded_command,
                exit_code=124,
                stdout=self._as_text(error.stdout),
                stderr=self._as_text(error.stderr),
                success=False,
                timed_out=True,
            )
        except OSError as error:
            return CommandResult(
                command=recorded_command,
                exit_code=1,
                stderr=str(error),
                success=False,
                timed_out=False,
            )

        return CommandResult(
            command=recorded_command,
            exit_code=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
            success=completed.returncode == 0,
            timed_out=False,
        )

    @staticmethod
    def _as_text(output: str | bytes | None) -> str:
        """Normalize partial timeout output to text."""
        if output is None:
            return ""
        if isinstance(output, bytes):
            return output.decode(errors="replace")
        return output
