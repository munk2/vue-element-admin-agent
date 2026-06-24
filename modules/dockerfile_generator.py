"""Generate an initial Dockerfile solely from README analysis results."""

from __future__ import annotations

import json
import shlex
from collections.abc import Mapping
from typing import Any

from config import (
    DEFAULT_HOST,
    DEFAULT_INSTALL_COMMAND,
    DEFAULT_NODE_IMAGE,
    DEFAULT_PORT,
    DEFAULT_START_COMMAND,
)
from modules.readme_analyzer import ProjectInfo


_NPM_TEMPLATE = """FROM {node_image}

WORKDIR /app

COPY package*.json ./

RUN git config --global url."https://github.com/".insteadOf git://github.com/

RUN {install_command}

COPY . .

EXPOSE {port}

ENV HOST={host}
ENV PORT={port}

CMD {start_command_json}
"""

_YARN_TEMPLATE = """FROM {node_image}

WORKDIR /app

COPY package.json yarn.lock ./

RUN git config --global url."https://github.com/".insteadOf git://github.com/

RUN {install_command}

COPY . .

EXPOSE {port}

ENV HOST={host}
ENV PORT={port}

CMD {start_command_json}
"""


class DockerfileGenerator:
    """Render Dockerfile text without accessing repository project files.

    The generator is a pure transformation. It accepts only a ProjectInfo
    instance or equivalent mapping and performs no file-system access,
    repository discovery, or project configuration inspection.
    """

    def generate(
        self,
        project_info: ProjectInfo | Mapping[str, Any],
    ) -> str:
        """Return Dockerfile text from README-derived project metadata."""
        if not isinstance(project_info, (ProjectInfo, Mapping)):
            raise TypeError("project_info must be ProjectInfo or a mapping")

        package_manager = str(
            self._value(project_info, "package_manager", "npm")
        ).lower()
        if package_manager not in {"npm", "yarn"}:
            package_manager = "npm"

        node_image = str(
            self._value(project_info, "node_image", DEFAULT_NODE_IMAGE)
        )
        host = str(self._value(project_info, "host", DEFAULT_HOST))
        port = self._port(self._value(project_info, "port", DEFAULT_PORT))
        install_command = self._install_command(project_info, package_manager)
        start_command = self._start_command(project_info, package_manager)
        start_command_json = json.dumps(
            shlex.split(start_command),
            ensure_ascii=False,
            separators=(", ", ": "),
        )

        template = _YARN_TEMPLATE if package_manager == "yarn" else _NPM_TEMPLATE
        return template.format(
            node_image=node_image,
            install_command=install_command,
            host=host,
            port=port,
            start_command_json=start_command_json,
        )

    @staticmethod
    def _value(
        project_info: ProjectInfo | Mapping[str, Any],
        field: str,
        default: Any,
    ) -> Any:
        """Return a non-empty field value or its safe default."""
        if isinstance(project_info, Mapping):
            value = project_info.get(field, default)
        else:
            value = getattr(project_info, field, default)
        return default if value is None or value == "" else value

    @classmethod
    def _install_command(
        cls,
        project_info: ProjectInfo | Mapping[str, Any],
        package_manager: str,
    ) -> str:
        """Select a package-manager-compatible dependency command."""
        command = str(
            cls._value(project_info, "install_command", DEFAULT_INSTALL_COMMAND)
        ).strip()

        if package_manager == "yarn":
            if command in {
                DEFAULT_INSTALL_COMMAND,
                "npm install",
                "yarn",
                "yarn install",
            }:
                return "yarn install --frozen-lockfile"
            return command

        if command in {"npm install", "yarn", "yarn install"}:
            return DEFAULT_INSTALL_COMMAND
        return command

    @classmethod
    def _start_command(
        cls,
        project_info: ProjectInfo | Mapping[str, Any],
        package_manager: str,
    ) -> str:
        """Select a package-manager-compatible service start command."""
        command = str(
            cls._value(project_info, "start_command", DEFAULT_START_COMMAND)
        ).strip()

        if package_manager == "yarn" and command == DEFAULT_START_COMMAND:
            return "yarn dev"
        if package_manager == "npm" and command == "yarn dev":
            return DEFAULT_START_COMMAND
        return command

    @staticmethod
    def _port(value: Any) -> int:
        """Return a valid TCP port or the configured safe default."""
        try:
            port = int(value)
        except (TypeError, ValueError):
            return DEFAULT_PORT
        return port if 1 <= port <= 65535 else DEFAULT_PORT
