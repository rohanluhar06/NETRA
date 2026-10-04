from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class BehavioralMemoryConfig:
    """Configuration for NETRA's bounded long-term behavioral memory."""

    ttl_seconds: float = 600.0
    max_entries: int = 100_000

    def __post_init__(self) -> None:
        if self.ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be greater than zero.")

        if self.max_entries <= 0:
            raise ValueError("max_entries must be greater than zero.")

    @property
    def ttl(self) -> timedelta:
        """Return the configured TTL as a timedelta."""

        return timedelta(seconds=self.ttl_seconds)


@dataclass
class BehavioralMemoryRecord:
    """Behavioral history for one source-destination relationship."""

    source: str
    destination: str
    first_seen: datetime
    last_seen: datetime
    observation_count: int = 1


class BehavioralMemory:
    """Stores bounded long-term source-destination behavior."""

    def __init__(
        self,
        config: BehavioralMemoryConfig | None = None,
    ) -> None:
        self.config = config or BehavioralMemoryConfig()
        self._records: dict[tuple[str, str], BehavioralMemoryRecord] = {}

    def observe(
        self,
        source: str,
        destination: str,
        timestamp: datetime,
    ) -> None:
        """Record an observation for a source-destination relationship."""

        self.expire(timestamp)

        key = (source, destination)

        record = self._records.get(key)

        if record is None:
            self._records[key] = BehavioralMemoryRecord(
                source=source,
                destination=destination,
                first_seen=timestamp,
                last_seen=timestamp,
            )
        else:
            record.last_seen = timestamp
            record.observation_count += 1

        self._enforce_capacity()

    def get(
        self,
        source: str,
        destination: str,
    ) -> BehavioralMemoryRecord | None:
        """Return the stored relationship, if present."""

        return self._records.get((source, destination))

    def size(self) -> int:
        """Return the number of active memory records."""

        return len(self._records)

    def expire(self, current_time: datetime) -> None:
        """Remove records that have exceeded the configured TTL."""

        expiration_time = current_time - self.config.ttl

        expired_keys = [
            key
            for key, record in self._records.items()
            if record.last_seen < expiration_time
        ]

        for key in expired_keys:
            del self._records[key]

    def _enforce_capacity(self) -> None:
        """Evict the least recently observed records when capacity is exceeded."""

        while len(self._records) > self.config.max_entries:
            oldest_key = min(
                self._records,
                key=lambda key: self._records[key].last_seen,
            )

            del self._records[oldest_key]