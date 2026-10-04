from datetime import datetime, timezone

from features import FeatureExtractor
from features.core.traffic import CoreTrafficFeatures
from schema import FeatureSource, FeatureStatus, FeatureValue, NETRAEvent
from features.window import FeatureWindow

class FakeFeatureExtractor(FeatureExtractor):
    def extract(self, events):
        return {
            "event_count": len(events),
        }


def make_event(
    flow_id: str,
    packet_count: FeatureValue | None = None,
    byte_count: FeatureValue | None = None,
) -> NETRAEvent:
    return NETRAEvent(
        timestamp=datetime(2026, 10, 2, 10, 0, 0, tzinfo=timezone.utc),
        source=FeatureSource.DATASET,
        flow_id=flow_id,
        src_ip="10.0.0.1",
        dst_ip="10.0.0.100",
        protocol=6,
        packet_count=packet_count,
        byte_count=byte_count,
    )


def test_feature_extractor_accepts_multiple_events():
    events = [
        make_event("flow-001"),
        make_event("flow-002"),
    ]

    extractor = FakeFeatureExtractor()

    features = extractor.extract(events)

    assert features["event_count"] == 2


def test_core_features_count_flows():
    events = [
        make_event("flow-001"),
        make_event("flow-002"),
        make_event("flow-003"),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(events)

    assert features["flow_count"] == 3


def test_core_features_sum_available_packet_counts():
    events = [
        make_event(
            "flow-001",
            packet_count=FeatureValue(
                value=100,
                status=FeatureStatus.AVAILABLE,
                source=FeatureSource.DATASET,
            ),
        ),
        make_event(
            "flow-002",
            packet_count=FeatureValue(
                value=50,
                status=FeatureStatus.AVAILABLE,
                source=FeatureSource.DATASET,
            ),
        ),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(events)

    assert features["packet_count"] == 150


def test_missing_packet_count_is_not_treated_as_zero():
    events = [
        make_event(
            "flow-001",
            packet_count=FeatureValue(
                value=100,
                status=FeatureStatus.AVAILABLE,
                source=FeatureSource.DATASET,
            ),
        ),
        make_event(
            "flow-002",
            packet_count=FeatureValue(
                value=None,
                status=FeatureStatus.MISSING,
                source=FeatureSource.DATASET,
            ),
        ),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(events)

    assert features["packet_count"] == 100


def test_missing_packet_counts_return_none_when_no_values_are_available():
    events = [
        make_event(
            "flow-001",
            packet_count=FeatureValue(
                value=None,
                status=FeatureStatus.MISSING,
                source=FeatureSource.NETFLOW,
            ),
        ),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(events)

    assert features["packet_count"] is None


def test_core_features_sum_available_byte_counts():
    events = [
        make_event(
            "flow-001",
            byte_count=FeatureValue(
                value=1000,
                status=FeatureStatus.AVAILABLE,
                source=FeatureSource.DATASET,
            ),
        ),
        make_event(
            "flow-002",
            byte_count=FeatureValue(
                value=2500,
                status=FeatureStatus.AVAILABLE,
                source=FeatureSource.DATASET,
            ),
        ),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(events)

    assert features["byte_count"] == 3500
def test_packet_rate_uses_window_duration():
    events = [
        make_event(
            "flow-001",
            packet_count=FeatureValue(
                value=100,
                status=FeatureStatus.AVAILABLE,
                source=FeatureSource.DATASET,
            ),
        ),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["packet_rate"] == 10.0


def test_byte_rate_uses_window_duration():
    events = [
        make_event(
            "flow-001",
            byte_count=FeatureValue(
                value=1000,
                status=FeatureStatus.AVAILABLE,
                source=FeatureSource.DATASET,
            ),
        ),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["byte_rate"] == 100.0


def test_flow_rate_uses_window_duration():
    events = [
        make_event("flow-001"),
        make_event("flow-002"),
        make_event("flow-003"),
        make_event("flow-004"),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=2),
    )

    assert features["flow_rate"] == 2.0


def test_rate_remains_missing_when_source_value_is_missing():
    events = [
        make_event(
            "flow-001",
            packet_count=FeatureValue(
                value=None,
                status=FeatureStatus.MISSING,
                source=FeatureSource.NETFLOW,
            ),
        ),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["packet_count"] is None
    assert features["packet_rate"] is None


def test_zero_available_value_produces_zero_rate():
    events = [
        make_event(
            "flow-001",
            packet_count=FeatureValue(
                value=0,
                status=FeatureStatus.AVAILABLE,
                source=FeatureSource.PCAP,
            ),
        ),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["packet_count"] == 0
    assert features["packet_rate"] == 0.0


def test_zero_window_duration_is_rejected():
    events = [
        make_event("flow-001"),
    ]

    extractor = CoreTrafficFeatures()

    try:
        extractor.extract(
            events,
            FeatureWindow(duration_seconds=0),
        )
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert str(exc) == "Window duration must be greater than zero."