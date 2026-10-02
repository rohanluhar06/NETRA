from schema.feature import FeatureStatus


class FeatureAvailabilityMask:
    """Tracks the availability status of NETRA features."""

    def __init__(self) -> None:
        self._features: dict[str, FeatureStatus] = {}

    def set_status(self, feature_name: str, status: FeatureStatus) -> None:
        self._features[feature_name] = status

    def get_status(self, feature_name: str) -> FeatureStatus | None:
        return self._features.get(feature_name)

    def is_available(self, feature_name: str) -> bool:
        return self.get_status(feature_name) == FeatureStatus.AVAILABLE

    def is_missing(self, feature_name: str) -> bool:
        return self.get_status(feature_name) == FeatureStatus.MISSING

    def as_dict(self) -> dict[str, FeatureStatus]:
        return self._features.copy()