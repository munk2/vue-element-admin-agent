"""Generate final execution, diagnosis, repair, and test reports."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, is_dataclass
from pathlib import Path
from typing import Any


@dataclass
class WorkflowReport:
    """Contain the final state and evidence for one workflow execution."""

    success: bool
    image_name: str = "my-vue"
    container_name: str = "my-vue-container"
    service_url: str = "http://localhost:9528"
    dockerfile_path: str = "Dockerfile"
    build_success: bool = False
    container_success: bool = False
    health_success: bool = False
    test_success: bool = False
    test_command: str = "npx jest tests/unit/utils/validate.spec.js"
    errors: list[Any] = field(default_factory=list)
    diagnoses: list[Any] = field(default_factory=list)
    repair_plans: list[Any] = field(default_factory=list)
    message: str = ""

    def __post_init__(self) -> None:
        """Generate a useful summary when the caller omits one."""
        if not self.message:
            self.message = (
                "Deployment and tests passed successfully."
                if self.success
                else self._failure_message()
            )

    def _failure_message(self) -> str:
        """Summarize failed stages, diagnoses, and suggested repairs."""
        stages = [
            name
            for name, passed in (
                ("build", self.build_success),
                ("container", self.container_success),
                ("health_check", self.health_success),
                ("test", self.test_success),
            )
            if not passed
        ]
        diagnosis_types = _extract_values(self.diagnoses, "error_type")
        actions = _extract_repair_actions(self.repair_plans)
        parts = ["Workflow failed at: " + (", ".join(stages) or "unknown") + "."]
        if diagnosis_types:
            parts.append("Diagnoses: " + ", ".join(diagnosis_types) + ".")
        if actions:
            parts.append("Suggested repairs: " + "; ".join(actions) + ".")
        return " ".join(parts)


class Reporter:
    """Serialize workflow reports as dictionaries or Markdown."""

    def to_dict(self, report: WorkflowReport) -> dict[str, Any]:
        """Convert a workflow report and nested dataclasses to a dictionary."""
        if not isinstance(report, WorkflowReport):
            raise TypeError("report must be a WorkflowReport")
        return _serialize(asdict(report))

    def to_markdown(self, report: WorkflowReport) -> str:
        """Render a human-readable Markdown execution report."""
        data = self.to_dict(report)
        status = "SUCCESS" if report.success else "FAILED"
        lines = [
            "# Workflow Report", "",
            f"- Overall status: **{status}**",
            f"- Message: {report.message}",
            f"- Docker image: {report.image_name}",
            f"- Container: {report.container_name}",
            f"- Service URL: {report.service_url}",
            f"- Dockerfile: {report.dockerfile_path}",
            f"- Test command: {report.test_command}", "",
            "## Stage Results", "",
            f"- Docker build: {_status(report.build_success)}",
            f"- Container run: {_status(report.container_success)}",
            f"- Health check: {_status(report.health_success)}",
            f"- Tests: {_status(report.test_success)}", "",
            "## Errors", "", _json_block(data["errors"]), "",
            "## Diagnoses", "", _json_block(data["diagnoses"]), "",
            "## Repair Plans", "", _json_block(data["repair_plans"]), "",
        ]
        return "\n".join(lines)

    def save_markdown(
        self,
        report: WorkflowReport,
        output_path: str | Path,
    ) -> Path:
        """Write Markdown to the requested path and return the final path."""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_markdown(report), encoding="utf-8")
        return path


def _serialize(value: Any) -> Any:
    """Recursively convert report values into JSON-compatible structures."""
    if is_dataclass(value) and not isinstance(value, type):
        return _serialize(asdict(value))
    if isinstance(value, dict):
        return {str(key): _serialize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialize(item) for item in value]
    return value


def _extract_values(items: list[Any], field_name: str) -> list[str]:
    """Extract named values from dataclasses, mappings, or objects."""
    values: list[str] = []
    for item in items:
        value = item.get(field_name) if isinstance(item, dict) else getattr(item, field_name, None)
        if value:
            values.append(str(value))
    return values


def _extract_repair_actions(plans: list[Any]) -> list[str]:
    """Extract readable action descriptions from repair plans."""
    actions: list[str] = []
    for plan in plans:
        plan_actions = plan.get("actions", []) if isinstance(plan, dict) else getattr(plan, "actions", ())
        for action in plan_actions:
            value = action.get("action") if isinstance(action, dict) else getattr(action, "action", None)
            if value:
                actions.append(str(value))
    return actions


def _status(success: bool) -> str:
    """Return a compact Markdown status label."""
    return "**PASS**" if success else "**FAIL**"


def _json_block(value: Any) -> str:
    """Render structured report details as a fenced JSON block."""
    return "~~~json\n" + json.dumps(value, ensure_ascii=False, indent=2) + "\n~~~"
