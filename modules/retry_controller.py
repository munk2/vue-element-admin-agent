"""Control bounded repair attempts and prevent infinite retry loops."""


class RetryController:
    """Track repair rounds against a configured maximum."""

    def __init__(self, max_rounds: int) -> None:
        """Initialize the retry controller."""
        self.max_rounds = max_rounds

    def can_retry(self, current_round: int) -> bool:
        """Return whether another repair round is permitted."""
        raise NotImplementedError

    def next_round(self, current_round: int) -> int:
        """Return the next repair round number."""
        raise NotImplementedError
