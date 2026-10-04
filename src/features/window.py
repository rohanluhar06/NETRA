from dataclasses import dataclass


@dataclass(frozen=True)
class FeatureWindow:
    """Describes the time interval represented by a feature calculation."""

    duration_seconds: float