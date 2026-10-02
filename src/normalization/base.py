from abc import ABC, abstractmethod
from collections.abc import Mapping

from schema import NETRAEvent


class DatasetNormalizer(ABC):
    """Base contract for converting raw dataset rows into NETRA events."""

    @abstractmethod
    def normalize(self, row: Mapping[str, object]) -> NETRAEvent:
        """Convert one raw dataset row into a canonical NETRA event."""
        raise NotImplementedError