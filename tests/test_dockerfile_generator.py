"""Unit tests for pure README-derived Dockerfile generation."""

from __future__ import annotations

import builtins

import pytest

from modules.dockerfile_generator import DockerfileGenerator
from modules.readme_analyzer import ProjectInfo


GIT_PROTOCOL_REWRITE = (
    'RUN git config --global url."https://github.com/".insteadOf '
    "git://github.com/"
)


def test_generates_default_npm_dockerfile() -> None:
    """Default project information should produce the required npm image."""
    dockerfile = DockerfileGenerator().generate(ProjectInfo())

    assert "FROM node:14-buster" in dockerfile
    assert "WORKDIR /app" in dockerfile
    assert "COPY package*.json ./" in dockerfile
    assert GIT_PROTOCOL_REWRITE in dockerfile
    assert "RUN npm install --legacy-peer-deps" in dockerfile
    assert dockerfile.index(GIT_PROTOCOL_REWRITE) < dockerfile.index(
        "RUN npm install --legacy-peer-deps"
    )
    assert "COPY . ." in dockerfile
    assert "EXPOSE 9528" in dockerfile
    assert "ENV HOST=0.0.0.0" in dockerfile
    assert "ENV PORT=9528" in dockerfile
    assert 'CMD ["npm", "run", "dev"]' in dockerfile


def test_generates_yarn_dockerfile() -> None:
    """Yarn metadata should produce the required frozen-lockfile variant."""
    project_info = ProjectInfo(
        package_manager="yarn",
        install_command="yarn install",
        start_command="yarn dev",
    )

    dockerfile = DockerfileGenerator().generate(project_info)

    assert "FROM node:14-buster" in dockerfile
    assert "COPY package.json yarn.lock ./" in dockerfile
    assert GIT_PROTOCOL_REWRITE in dockerfile
    assert "RUN yarn install --frozen-lockfile" in dockerfile
    assert dockerfile.index(GIT_PROTOCOL_REWRITE) < dockerfile.index(
        "RUN yarn install --frozen-lockfile"
    )
    assert "EXPOSE 9528" in dockerfile
    assert "ENV HOST=0.0.0.0" in dockerfile
    assert "ENV PORT=9528" in dockerfile
    assert 'CMD ["yarn", "dev"]' in dockerfile
    assert "COPY package*.json ./" not in dockerfile


def test_uses_project_info_runtime_values() -> None:
    """Runtime values should come from the supplied project information."""
    project_info = ProjectInfo(
        node_image="node:18-buster",
        install_command="npm ci",
        start_command="npm run serve",
        host="127.0.0.1",
        port=8080,
    )

    dockerfile = DockerfileGenerator().generate(project_info)

    assert "FROM node:18-buster" in dockerfile
    assert "RUN npm ci" in dockerfile
    assert "EXPOSE 8080" in dockerfile
    assert "ENV HOST=127.0.0.1" in dockerfile
    assert "ENV PORT=8080" in dockerfile
    assert 'CMD ["npm", "run", "serve"]' in dockerfile


def test_mapping_with_missing_fields_uses_safe_defaults() -> None:
    """An equivalent partial mapping should receive safe README defaults."""
    dockerfile = DockerfileGenerator().generate({})

    assert "FROM node:14-buster" in dockerfile
    assert "RUN npm install --legacy-peer-deps" in dockerfile
    assert "EXPOSE 9528" in dockerfile
    assert "ENV HOST=0.0.0.0" in dockerfile
    assert "ENV PORT=9528" in dockerfile
    assert 'CMD ["npm", "run", "dev"]' in dockerfile


def test_yarn_mapping_with_missing_commands_uses_yarn_defaults() -> None:
    """A partial yarn mapping should not inherit npm commands."""
    dockerfile = DockerfileGenerator().generate({"package_manager": "yarn"})

    assert "RUN yarn install --frozen-lockfile" in dockerfile
    assert 'CMD ["yarn", "dev"]' in dockerfile


def test_generator_does_not_access_repository_files(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Generation must not inspect package, config, source, or test files."""

    def fail_open(*args: object, **kwargs: object) -> None:
        raise AssertionError("Dockerfile generation attempted file-system access")

    monkeypatch.setattr(builtins, "open", fail_open)
    dockerfile = DockerfileGenerator().generate(ProjectInfo())

    assert "COPY package*.json ./" in dockerfile


@pytest.mark.parametrize("invalid_value", [None, "README", 9528])
def test_rejects_non_project_info_input(invalid_value: object) -> None:
    """Only ProjectInfo or equivalent mapping inputs are accepted."""
    with pytest.raises(
        TypeError,
        match="project_info must be ProjectInfo or a mapping",
    ):
        DockerfileGenerator().generate(invalid_value)  # type: ignore[arg-type]
