"""Tests for workflow report serialization and Markdown output."""

from pathlib import Path

from modules.reporter import Reporter, WorkflowReport


def successful_report() -> WorkflowReport:
    """Create a fully successful workflow report."""
    return WorkflowReport(
        success=True,
        build_success=True,
        container_success=True,
        health_success=True,
        test_success=True,
    )


def test_to_dict_contains_report_fields() -> None:
    data = Reporter().to_dict(successful_report())

    assert data["success"] is True
    assert data["image_name"] == "my-vue"
    assert data["container_name"] == "my-vue-container"
    assert data["service_url"] == "http://localhost:9528"


def test_markdown_contains_required_runtime_identifiers() -> None:
    markdown = Reporter().to_markdown(successful_report())

    assert "my-vue" in markdown
    assert "my-vue-container" in markdown
    assert "http://localhost:9528" in markdown
    assert "npx jest tests/unit/utils/validate.spec.js" in markdown


def test_success_report_message_confirms_deployment_and_tests() -> None:
    report = successful_report()

    assert "Deployment" in report.message
    assert "tests passed" in report.message
    assert "**SUCCESS**" in Reporter().to_markdown(report)


def test_failure_report_contains_errors_diagnoses_and_repairs() -> None:
    report = WorkflowReport(
        success=False,
        build_success=True,
        container_success=True,
        health_success=True,
        test_success=False,
        errors=[{"stage": "test", "exit_code": 1, "stderr": "assertion failed"}],
        diagnoses=[{
            "error_type": "jest_test_failed",
            "message": "Jest exited with a non-zero status.",
        }],
        repair_plans=[{
            "error_type": "jest_test_failed",
            "actions": [{
                "target": "src/utils/validate.js",
                "action": "Compare implementation with expected behavior.",
            }],
        }],
    )

    markdown = Reporter().to_markdown(report)

    assert "Workflow failed at: test" in report.message
    assert "jest_test_failed" in report.message
    assert "Suggested repairs" in report.message
    assert "assertion failed" in markdown
    assert "jest_test_failed" in markdown
    assert "Compare implementation with expected behavior." in markdown


def test_save_markdown_writes_requested_temporary_file(tmp_path: Path) -> None:
    output_path = tmp_path / "nested" / "final_report.md"

    saved_path = Reporter().save_markdown(successful_report(), output_path)

    assert saved_path == output_path
    assert output_path.is_file()
    content = output_path.read_text(encoding="utf-8")
    assert "# Workflow Report" in content
    assert "my-vue-container" in content
