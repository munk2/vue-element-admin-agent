"""Read approved repository files only after a workflow failure."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from modules.error_diagnoser import Diagnosis


ALLOWED_FILES = frozenset({
    "package.json", "package-lock.json", "yarn.lock", "vue.config.js",
    ".env", ".env.development", "babel.config.js", "jest.config.js",
    "src/utils/validate.js", "tests/unit/utils/validate.spec.js",
})

FILES_BY_ERROR_TYPE: dict[str, tuple[str, ...]] = {
    "dependency_install_failed": ("package.json", "package-lock.json", "yarn.lock"),
    "node_sass_failed": ("package.json", "package-lock.json", "yarn.lock"),
    "node_version_incompatible": ("package.json", "package-lock.json", "yarn.lock"),
    "health_check_failed": ("package.json", "vue.config.js", ".env", ".env.development"),
    "jest_test_failed": (
        "package.json", "babel.config.js", "jest.config.js",
        "src/utils/validate.js", "tests/unit/utils/validate.spec.js",
    ),
    "docker_build_failed": ("package.json", "package-lock.json", "yarn.lock"),
    "container_run_failed": ("package.json", "vue.config.js", ".env", ".env.development"),
}


@dataclass(frozen=True)
class DiagnosticContext:
    """Contain allowlisted files read for a diagnosed failure."""

    error_type: str
    files: dict[str, str]
    missing_files: tuple[str, ...]


class DiagnosticReader:
    """Enforce failure-gated, allowlisted access to diagnostic files."""

    def read(
        self,
        repo_path: str,
        diagnosis: Diagnosis,
        *,
        failure_confirmed: bool,
    ) -> DiagnosticContext:
        """Read the minimum allowlisted files required by a diagnosis."""
        if not failure_confirmed:
            raise PermissionError(
                "diagnostic files may be read only after a confirmed failure"
            )

        root = Path(repo_path).resolve()
        files: dict[str, str] = {}
        missing: list[str] = []

        for relative_path in self.recommended_files(diagnosis.error_type):
            if relative_path not in ALLOWED_FILES:
                continue
            path = (root / relative_path).resolve()
            if root != path and root not in path.parents:
                continue
            if not path.is_file():
                missing.append(relative_path)
                continue
            files[relative_path] = path.read_text(encoding="utf-8")

        return DiagnosticContext(
            error_type=diagnosis.error_type,
            files=files,
            missing_files=tuple(missing),
        )

    @staticmethod
    def recommended_files(error_type: str) -> tuple[str, ...]:
        """Return the allowlisted files relevant to an error type."""
        return FILES_BY_ERROR_TYPE.get(error_type, ())
