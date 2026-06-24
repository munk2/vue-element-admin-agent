"""Define polling-based HTTP service health checks."""

from __future__ import annotations

import time

from config import HEALTH_CHECK_INTERVAL, HEALTH_CHECK_RETRIES, SERVICE_URL
from modules.command_runner import CommandResult, CommandRunner


class HealthChecker:
    """Check whether the deployed service becomes reachable."""

    def __init__(self, command_runner: CommandRunner | None = None) -> None:
        """Initialize with an injectable command runner."""
        self.command_runner = command_runner or CommandRunner()

    def check(
        self,
        url: str = SERVICE_URL,
        retries: int = HEALTH_CHECK_RETRIES,
        interval: float = HEALTH_CHECK_INTERVAL,
    ) -> CommandResult:
        """Poll a service URL until success or retry exhaustion."""
        if retries < 1:
            raise ValueError("retries must be at least 1")
        if interval < 0:
            raise ValueError("interval must be non-negative")

        command = ["curl", "-I", url]
        last_result: CommandResult | None = None

        for attempt in range(retries):
            last_result = self.command_runner.run(command)
            if last_result.exit_code == 0:
                return last_result
            if attempt < retries - 1:
                time.sleep(interval)

        assert last_result is not None
        return last_result
