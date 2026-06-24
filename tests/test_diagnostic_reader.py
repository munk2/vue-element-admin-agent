"""Tests for failure-gated, allowlisted diagnostic file reading."""

from pathlib import Path

import pytest

from modules.diagnostic_reader import DiagnosticReader
from modules.error_diagnoser import Diagnosis


def diagnosis(error_type: str) -> Diagnosis:
    return Diagnosis(error_type, "test", "message", (), "action")


def write(root: Path, relative_path: str, content: str) -> None:
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_reads_only_allowlisted_recommended_files(tmp_path: Path) -> None:
    write(tmp_path, "package.json", '{"name": "demo"}')
    write(tmp_path, "package-lock.json", "{}")
    write(tmp_path, "secret.txt", "do not read")

    context = DiagnosticReader().read(
        str(tmp_path), diagnosis("dependency_install_failed"), failure_confirmed=True
    )

    assert context.files == {
        "package.json": '{"name": "demo"}',
        "package-lock.json": "{}",
    }
    assert "secret.txt" not in context.files


def test_missing_files_are_skipped_and_recorded(tmp_path: Path) -> None:
    write(tmp_path, "package.json", "{}")

    context = DiagnosticReader().read(
        str(tmp_path), diagnosis("dependency_install_failed"), failure_confirmed=True
    )

    assert context.files == {"package.json": "{}"}
    assert context.missing_files == ("package-lock.json", "yarn.lock")


def test_reader_is_blocked_before_confirmed_failure(tmp_path: Path) -> None:
    write(tmp_path, "package.json", "{}")

    with pytest.raises(PermissionError):
        DiagnosticReader().read(
            str(tmp_path), diagnosis("dependency_install_failed"),
            failure_confirmed=False,
        )


def test_error_types_recommend_different_files() -> None:
    reader = DiagnosticReader()
    dependency = reader.recommended_files("dependency_install_failed")
    health = reader.recommended_files("health_check_failed")
    jest = reader.recommended_files("jest_test_failed")

    assert dependency != health
    assert health != jest
    assert "src/utils/validate.js" in jest
    assert "vue.config.js" in health
    assert "package-lock.json" in dependency
