"""Unit tests for README-only project metadata analysis."""

from __future__ import annotations

import builtins

import pytest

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
from modules.readme_analyzer import ProjectInfo, ReadmeAnalyzer


def test_empty_readme_uses_all_defaults() -> None:
    """An empty README should produce the documented safe defaults."""
    result = ReadmeAnalyzer().analyze("")

    assert result == ProjectInfo(
        framework=DEFAULT_FRAMEWORK,
        package_manager=DEFAULT_PACKAGE_MANAGER,
        node_image=DEFAULT_NODE_IMAGE,
        install_command=DEFAULT_INSTALL_COMMAND,
        start_command=DEFAULT_START_COMMAND,
        host=DEFAULT_HOST,
        port=DEFAULT_PORT,
        test_command=TEST_COMMAND,
    )


def test_detects_vue_node_npm_commands_and_port() -> None:
    """Explicit npm instructions should be reflected in project metadata."""
    readme = """
    # Vue Element Admin
    This Vue.js application requires Node.js.
    npm install
    npm run dev
    Open http://localhost:9528 after startup.
    """

    result = ReadmeAnalyzer().analyze(readme)

    assert result.framework == "vue"
    assert result.package_manager == "npm"
    assert result.node_image == "node:14-buster"
    assert result.install_command == "npm install"
    assert result.start_command == "npm run dev"
    assert result.host == "0.0.0.0"
    assert result.port == 9528
    assert result.test_command == TEST_COMMAND


def test_detects_yarn_install_and_yarn_dev() -> None:
    """Explicit yarn commands should select yarn as the package manager."""
    result = ReadmeAnalyzer().analyze(
        "Vue frontend powered by Node.js\nyarn install\nyarn dev"
    )

    assert result.package_manager == "yarn"
    assert result.install_command == "yarn install"
    assert result.start_command == "yarn dev"


def test_yarn_shorthand_is_recognized_as_install_command() -> None:
    """A standalone yarn command should be treated as dependency install."""
    result = ReadmeAnalyzer().analyze("Install dependencies with yarn.")

    assert result.package_manager == "yarn"
    assert result.install_command == "yarn install"
    assert result.start_command == DEFAULT_START_COMMAND


def test_npm_wins_when_npm_and_yarn_evidence_is_tied() -> None:
    """Ambiguous README instructions should fall back to npm defaults."""
    result = ReadmeAnalyzer().analyze(
        "Use npm install or yarn install, then npm run dev or yarn dev."
    )

    assert result.package_manager == "npm"
    assert result.install_command == "npm install"
    assert result.start_command == "npm run dev"


def test_analyzer_does_not_access_the_file_system(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """README analysis must not open package, config, source, or test files."""

    def fail_open(*args: object, **kwargs: object) -> None:
        raise AssertionError("README analysis attempted file-system access")

    monkeypatch.setattr(builtins, "open", fail_open)
    result = ReadmeAnalyzer().analyze(
        "Vue Node.js\nnpm install\nnpm run dev\n9528"
    )

    assert result.package_manager == "npm"
    assert result.port == 9528


@pytest.mark.parametrize("invalid_value", [None, 123, b"Vue"])
def test_rejects_non_string_input(invalid_value: object) -> None:
    """The analyzer contract requires README text rather than paths or bytes."""
    with pytest.raises(TypeError, match="readme_text must be a string"):
        ReadmeAnalyzer().analyze(invalid_value)  # type: ignore[arg-type]
