from abc import ABC, abstractmethod
from collections.abc import Iterator

from schema import NETRAEvent


class IngestionAdapter(ABC):
    """Base contract for all NETRA ingestion adapters."""

    @abstractmethod
    def read(self) -> Iterator[NETRAEvent]:
        """Read source data and yield normalized NETRA events."""
        raise NotImplementedError