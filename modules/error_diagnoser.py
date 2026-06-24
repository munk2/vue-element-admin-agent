"""Classify collected command errors using fixed diagnostic rules."""

from __future__ import annotations

from dataclasses import dataclass

from modules.error_collector import ErrorRecord


@dataclass(frozen=True)
class Diagnosis:
    """Describe a classified error and a safe next action."""

    error_type: str
    stage: str
    message: str
    evidence: tuple[str, ...]
    suggested_action: str


class ErrorDiagnoser:
    """Classify supplied error data without reading repository files."""

    def diagnose(self, error: ErrorRecord | str) -> Diagnosis:
        """Classify an error record or raw error text using fixed rules."""
        record = self._normalize(error)
        text = f"{record.stdout}\n{record.stderr}".lower()
        evidence = self._evidence(record)

        if record.timed_out:
            return self._diagnosis(
                "command_timeout", record.stage,
                "The command exceeded its configured timeout.", evidence,
                "Review the timeout and investigate why the command stalled.",
            )
        if self._contains(text, "node-sass", "node-gyp", "gyp err", "make failed"):
            return self._diagnosis(
                "node_sass_failed", record.stage,
                "A native Sass or node-gyp build failed.", evidence,
                "Check Node compatibility and required native build tools.",
            )
        if self._contains(
            text, "unsupported engine", "incompatible node",
            "node version", "not compatible with your version of node",
        ):
            return self._diagnosis(
                "node_version_incompatible", record.stage,
                "The selected Node.js version is incompatible.", evidence,
                "Use a Node.js image compatible with the project dependencies.",
            )
        if self._contains(text, "npm err", "eresolve", "peer dependency"):
            return self._diagnosis(
                "dependency_install_failed", record.stage,
                "Dependency installation failed.", evidence,
                "Review dependency resolution and the installation strategy.",
            )
        if self._contains(text, "address already in use", "port is already allocated"):
            return self._diagnosis(
                "port_bind_failed", record.stage,
                "The requested host port is already in use.", evidence,
                "Release the port or choose an available host port.",
            )
        stage = record.stage.lower()
        if not record.success and stage in {"health", "health_check", "health-check"}:
            return self._diagnosis(
                "health_check_failed", record.stage,
                "The service did not pass its health check.", evidence,
                "Inspect service startup and host/port binding.",
            )
        if record.exit_code != 0 and stage in {"test", "test_runner", "jest"}:
            return self._diagnosis(
                "jest_test_failed", record.stage,
                "The Jest command exited with a non-zero status.", evidence,
                "Inspect Jest output and diagnose the failing test or code.",
            )
        if not record.success and stage in {"build", "docker_build"}:
            return self._diagnosis(
                "docker_build_failed", record.stage,
                "The Docker image build failed.", evidence,
                "Inspect the Docker build logs and failing build step.",
            )
        if not record.success and stage in {"run", "container", "container_run"}:
            return self._diagnosis(
                "container_run_failed", record.stage,
                "The Docker container failed to start or run.", evidence,
                "Inspect the container command, state, and logs.",
            )
        return self._diagnosis(
            "unknown_error", record.stage,
            "The error did not match a known diagnostic rule.", evidence,
            "Review the captured command output manually.",
        )

    @staticmethod
    def _normalize(error: ErrorRecord | str) -> ErrorRecord:
        if isinstance(error, ErrorRecord):
            return error
        if isinstance(error, str):
            return ErrorRecord(
                stage="unknown", command="", exit_code=1,
                stdout="", stderr=error, timed_out=False, success=False,
            )
        raise TypeError("error must be an ErrorRecord or string")

    @staticmethod
    def _contains(text: str, *patterns: str) -> bool:
        return any(pattern in text for pattern in patterns)

    @staticmethod
    def _evidence(record: ErrorRecord) -> tuple[str, ...]:
        items = [f"exit_code={record.exit_code}"]
        if record.timed_out:
            items.append("timed_out=True")
        if record.stdout.strip():
            items.append(f"stdout: {record.stdout.strip()}")
        if record.stderr.strip():
            items.append(f"stderr: {record.stderr.strip()}")
        return tuple(items)

    @staticmethod
    def _diagnosis(
        error_type: str,
        stage: str,
        message: str,
        evidence: tuple[str, ...],
        suggested_action: str,
    ) -> Diagnosis:
        return Diagnosis(
            error_type=error_type,
            stage=stage,
            message=message,
            evidence=evidence,
            suggested_action=suggested_action,
        )
