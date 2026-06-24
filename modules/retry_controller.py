"""Control bounded repair attempts and prevent infinite retry loops."""

from config import MAX_REPAIR_ROUNDS


class RetryController:
    """Track repair rounds against a configured maximum."""

    def __init__(self, max_rounds: int = MAX_REPAIR_ROUNDS) -> None:
        """Initialize the retry controller."""
        if max_rounds < 0:
            raise ValueError("max_rounds must be non-negative")
        self.max_rounds = max_rounds

    def should_retry(self, current_round: int, last_success: bool) -> bool:
        """Return whether another repair round should run."""
        if current_round < 0:
            raise ValueError("current_round must be non-negative")
        return not last_success and current_round < self.max_rounds

    def next_round(self, current_round: int) -> int:
        """Return the next repair round number."""
        if current_round < 0:
            raise ValueError("current_round must be non-negative")
        return current_round + 1
