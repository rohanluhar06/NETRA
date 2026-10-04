from abc import ABC, abstractmethod
from collections.abc import Sequence

from schema import NETRAEvent


class FeatureExtractor(ABC):
    """Base contract for universal NETRA feature extractors."""

    @abstractmethod
    def extract(self, events: Sequence[NETRAEvent]) -> dict[str, object]:
        """Extract features from a collection of NETRA events."""
        raise NotImplementedError