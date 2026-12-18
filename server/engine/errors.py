"""Detection engine exceptions."""
from __future__ import annotations


class DataQualityError(Exception):
    """Raised when the quarantine rate exceeds EngineConfig.max_quarantine_rate."""

    def __init__(self, message: str, quarantine_rate: float, threshold: float) -> None:
        super().__init__(message)
        self.quarantine_rate = quarantine_rate
        self.threshold = threshold
