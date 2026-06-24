"""Command-line entry point for the Vue Element Admin deployment agent."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from config import (
    CONTAINER_NAME,
    DEFAULT_PORT,
    HEALTH_CHECK_INTERVAL,
    HEALTH_CHECK_RETRIES,
    IMAGE_NAME,
    MAX_REPAIR_ROUNDS,
    TEST_COMMAND,
)


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI parser without starting the agent workflow."""
    parser = argparse.ArgumentParser(
        description="Generate, deploy, diagnose, and repair a Vue project."
    )
    readme_group = parser.add_mutually_exclusive_group(required=True)
    readme_group.add_argument("--readme", help="Path to the README input file.")
    readme_group.add_argument("--readme-content", help="README text supplied directly.")
    parser.add_argument("--repo-path", required=True, help="Docker build context path.")
    parser.add_argument("--repo-url", help="Optional source repository URL.")
    parser.add_argument("--workspace", default=".", help="Agent workspace directory.")
    parser.add_argument("--image-name", default=IMAGE_NAME)
    parser.add_argument("--container-name", default=CONTAINER_NAME)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--test-command", default=TEST_COMMAND)
    parser.add_argument("--max-repair-rounds", type=int, default=MAX_REPAIR_ROUNDS)
    parser.add_argument("--health-check-retries", type=int, default=HEALTH_CHECK_RETRIES)
    parser.add_argument("--health-check-interval", type=int, default=HEALTH_CHECK_INTERVAL)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Parse CLI arguments; workflow orchestration will be added later."""
    build_parser().parse_args(argv)
    # TODO: Create the agent context and orchestrate the two-stage workflow.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
