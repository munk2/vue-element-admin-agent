"""Analyze caller-provided README text without reading repository files."""

from __future__ import annotations

import re
from dataclasses import dataclass

from config import (
    DEFAULT_FRAMEWORK,
    DEFAULT_HOST,
    DEFAULT_INSTALL_COMMAND,
    DEFAULT_NODE_IMAGE,
    DEFAULT_PACKAGE_MANAGER,
    DEFAULT_PORT,
    DEFAULT_START_COMMAND,
    TEST_COMMAND,
)


@dataclass(frozen=True)
class ProjectInfo:
    """Project runtime hints inferred exclusively from README text."""

    framework: str = DEFAULT_FRAMEWORK
    package_manager: str = DEFAULT_PACKAGE_MANAGER
    node_image: str = DEFAULT_NODE_IMAGE
    install_command: str = DEFAULT_INSTALL_COMMAND
    start_command: str = DEFAULT_START_COMMAND
    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    test_command: str = TEST_COMMAND


class ReadmeAnalyzer:
    """Extract project hints exclusively from caller-provided README text."""

    _VUE_PATTERN = re.compile(r"\bvue(?:\.js)?\b", re.IGNORECASE)
    _NODE_PATTERN = re.compile(r"\bnode(?:\.js)?\b", re.IGNORECASE)
    _NPM_INSTALL_PATTERN = re.compile(r"\bnpm\s+install\b", re.IGNORECASE)
    _YARN_PATTERN = re.compile(r"\byarn\b", re.IGNORECASE)
    _YARN_INSTALL_PATTERN = re.compile(r"\byarn\s+install\b", re.IGNORECASE)
    _NPM_DEV_PATTERN = re.compile(r"\bnpm\s+run\s+dev\b", re.IGNORECASE)
    _YARN_DEV_PATTERN = re.compile(r"(?<!npm\s)\byarn\s+dev\b", re.IGNORECASE)
    _PORT_9528_PATTERN = re.compile(r"(?<!\d)9528(?!\d)")

    def analyze(self, readme_text: str) -> ProjectInfo:
        """Return metadata inferred only from caller-provided README text.

        The method performs no file-system access. It remains isolated from
        package manifests, Vue configuration, source code, and tests.

        Raises:
            TypeError: If readme_text is not a string.
        """
        if not isinstance(readme_text, str):
            raise TypeError("readme_text must be a string")

        has_vue = bool(self._VUE_PATTERN.search(readme_text))
        has_node = bool(self._NODE_PATTERN.search(readme_text))
        has_npm_install = bool(self._NPM_INSTALL_PATTERN.search(readme_text))
        has_yarn = bool(self._YARN_PATTERN.search(readme_text))
        has_yarn_install = bool(self._YARN_INSTALL_PATTERN.search(readme_text))
        has_npm_dev = bool(self._NPM_DEV_PATTERN.search(readme_text))
        has_yarn_dev = bool(self._YARN_DEV_PATTERN.search(readme_text))
        has_port_9528 = bool(self._PORT_9528_PATTERN.search(readme_text))

        package_manager = self._select_package_manager(
            has_npm_install=has_npm_install,
            has_yarn=has_yarn,
            has_yarn_install=has_yarn_install,
            has_npm_dev=has_npm_dev,
            has_yarn_dev=has_yarn_dev,
        )

        if package_manager == "yarn":
            install_command = (
                "yarn install" if has_yarn else DEFAULT_INSTALL_COMMAND
            )
            start_command = "yarn dev" if has_yarn_dev else DEFAULT_START_COMMAND
        else:
            install_command = (
                "npm install" if has_npm_install else DEFAULT_INSTALL_COMMAND
            )
            start_command = "npm run dev" if has_npm_dev else DEFAULT_START_COMMAND

        # Recognize the supported signals while retaining target-safe defaults.
        framework = "vue" if has_vue else DEFAULT_FRAMEWORK
        node_image = DEFAULT_NODE_IMAGE if has_node else DEFAULT_NODE_IMAGE
        port = 9528 if has_port_9528 else DEFAULT_PORT

        return ProjectInfo(
            framework=framework,
            package_manager=package_manager,
            node_image=node_image,
            install_command=install_command,
            start_command=start_command,
            host=DEFAULT_HOST,
            port=port,
            test_command=TEST_COMMAND,
        )

    @staticmethod
    def _select_package_manager(
        *,
        has_npm_install: bool,
        has_yarn: bool,
        has_yarn_install: bool,
        has_npm_dev: bool,
        has_yarn_dev: bool,
    ) -> str:
        """Choose a package manager from explicit README command evidence."""
        yarn_score = int(has_yarn_install) + int(has_yarn_dev)
        npm_score = int(has_npm_install) + int(has_npm_dev)
        if yarn_score > npm_score or (yarn_score == npm_score == 0 and has_yarn):
            return "yarn"
        return DEFAULT_PACKAGE_MANAGER
