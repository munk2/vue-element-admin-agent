"""Plan bounded, explainable repairs without modifying files."""

from __future__ import annotations

from dataclasses import dataclass

from modules.diagnostic_reader import DiagnosticContext
from modules.error_diagnoser import Diagnosis


@dataclass(frozen=True)
class RepairAction:
    """Describe one proposed repair without applying it."""

    target: str
    action: str


@dataclass(frozen=True)
class RepairPlan:
    """Contain a bounded, non-mutating repair recommendation."""

    error_type: str
    target_files: tuple[str, ...]
    actions: tuple[RepairAction, ...]
    rationale: str


class RepairPlanner:
    """Produce bounded repair plans without weakening tests."""

    def plan(self, diagnosis: Diagnosis, context: DiagnosticContext) -> RepairPlan:
        """Return proposed repairs without modifying any files."""
        planners = {
            "dependency_install_failed": self._dependency_plan,
            "node_sass_failed": self._node_sass_plan,
            "node_version_incompatible": self._node_version_plan,
            "port_bind_failed": self._port_plan,
            "health_check_failed": self._health_plan,
            "jest_test_failed": self._jest_plan,
            "docker_build_failed": self._docker_build_plan,
            "container_run_failed": self._container_run_plan,
        }
        return planners.get(diagnosis.error_type, self._unknown_plan)(diagnosis, context)

    @staticmethod
    def _make(diagnosis, targets, actions, rationale) -> RepairPlan:
        return RepairPlan(diagnosis.error_type, targets, actions, rationale)

    def _dependency_plan(self, diagnosis, context) -> RepairPlan:
        return self._make(
            diagnosis,
            ("Dockerfile", "package.json", "package-lock.json", "yarn.lock"),
            (RepairAction("Dockerfile", "Use npm install --legacy-peer-deps or the matching lockfile strategy."),),
            "Dependency resolution errors require an installation strategy review.",
        )

    def _node_sass_plan(self, diagnosis, context) -> RepairPlan:
        return self._make(
            diagnosis,
            ("Dockerfile", "package.json"),
            (RepairAction("Dockerfile", "Use node:14-buster or node:12-buster and avoid Alpine images."),),
            "node-sass and node-gyp require compatible Node and native build tools.",
        )

    def _node_version_plan(self, diagnosis, context) -> RepairPlan:
        return self._make(
            diagnosis,
            ("Dockerfile", "package.json"),
            (RepairAction("Dockerfile", "Switch to a dependency-compatible Node image version."),),
            "The current Node runtime is incompatible with project dependencies.",
        )

    def _port_plan(self, diagnosis, context) -> RepairPlan:
        return self._make(
            diagnosis,
            (),
            (RepairAction("container runtime", "Remove the old container or select an available host port."),),
            "The requested host port is already allocated.",
        )

    def _health_plan(self, diagnosis, context) -> RepairPlan:
        return self._make(
            diagnosis,
            ("Dockerfile", "package.json", "vue.config.js", ".env.development"),
            (
                RepairAction("Dockerfile", "Ensure HOST=0.0.0.0 and PORT=9528."),
                RepairAction("package.json / vue.config.js", "Verify the service startup command, host, and port settings."),
            ),
            "Containerized services must bind externally on the expected port.",
        )

    def _jest_plan(self, diagnosis, context) -> RepairPlan:
        return self._make(
            diagnosis,
            ("tests/unit/utils/validate.spec.js", "src/utils/validate.js"),
            (RepairAction(
                "tests/unit/utils/validate.spec.js and src/utils/validate.js",
                "Compare expected behavior with the implementation; do not weaken tests.",
            ),),
            "Jest failures require targeted comparison of test and source behavior.",
        )

    def _docker_build_plan(self, diagnosis, context) -> RepairPlan:
        return self._make(
            diagnosis,
            ("Dockerfile", "package.json", "package-lock.json", "yarn.lock"),
            (RepairAction("Dockerfile", "Review the failing build step and dependency installation command."),),
            "The generic Docker build failure needs build-step inspection.",
        )

    def _container_run_plan(self, diagnosis, context) -> RepairPlan:
        return self._make(
            diagnosis,
            ("Dockerfile", "package.json", "vue.config.js"),
            (RepairAction("container runtime / Dockerfile", "Inspect docker logs and verify the container startup command."),),
            "Container startup failures commonly involve CMD or runtime configuration.",
        )

    def _unknown_plan(self, diagnosis, context) -> RepairPlan:
        return self._make(
            diagnosis,
            tuple(context.files),
            (RepairAction("diagnostic evidence", "Review captured evidence manually."),),
            "No safe automated repair recommendation matched this error.",
        )
