"""Define polling-based HTTP service health checks."""

from __future__ import annotations

from modules.command_runner import CommandResult


class HealthChecker:
    """Check whether the deployed service becomes reachable."""

    def check(self, url: str, retries: int, interval: int) -> CommandResult:
        """Poll a service URL until success or retry exhaustion."""
        raise NotImplementedError
