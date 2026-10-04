from dataclasses import dataclass
from datetime import datetime, timedelta
from collections.abc import Sequence

from schema import NETRAEvent


@dataclass(frozen=True)
class TemporalWindowConfig:
    """Configuration for NETRA's short-term temporal detection window."""

    window_seconds: float = 10.0
    stride_seconds: float = 1.0

    def __post_init__(self) -> None:
        if self.window_seconds <= 0:
            raise ValueError("window_seconds must be greater than zero.")

        if self.stride_seconds <= 0:
            raise ValueError("stride_seconds must be greater than zero.")

        if self.stride_seconds > self.window_seconds:
            raise ValueError(
                "stride_seconds cannot be greater than window_seconds."
            )


@dataclass(frozen=True)
class TemporalWindow:
    """A collection of events belonging to one time interval."""

    start: datetime
    end: datetime
    events: tuple[NETRAEvent, ...]

    def contains(self, timestamp: datetime) -> bool:
        """Return whether a timestamp belongs to this window."""

        return self.start <= timestamp < self.end


class RollingWindowEngine:
    """Builds overlapping temporal windows from NETRA events."""

    def __init__(
        self,
        config: TemporalWindowConfig | None = None,
    ) -> None:
        self.config = config or TemporalWindowConfig()

    def build_window(
        self,
        start: datetime,
        events: Sequence[NETRAEvent],
    ) -> TemporalWindow:
        """Build one window starting at the supplied timestamp."""

        duration = timedelta(seconds=self.config.window_seconds)
        end = start + duration

        window_events = tuple(
            event
            for event in events
            if start <= event.timestamp < end
        )

        return TemporalWindow(
            start=start,
            end=end,
            events=window_events,
        )

    def next_start(self, start: datetime) -> datetime:
        """Return the start timestamp of the next rolling window."""

        return start + timedelta(seconds=self.config.stride_seconds)