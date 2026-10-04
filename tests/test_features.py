from datetime import datetime, timezone

from features.base import FeatureExtractor
from features.core.traffic import CoreTrafficFeatures
from features.window import FeatureWindow
from schema import FeatureSource, FeatureStatus, FeatureValue, NETRAEvent


class FakeFeatureExtractor(FeatureExtractor):
    def extract(self, events):
        return {"event_count": len(events)}


def make_event(
    flow_id: str,
    src_ip: str = "10.0.0.1",
    dst_ip: str = "10.0.0.100",
    src_port: int | None = 12345,
    dst_port: int | None = 80,
    packet_count: int | None = 10,
    byte_count: int | None = 1000,
    timestamp: datetime | None = None,
) -> NETRAEvent:
    return NETRAEvent(
        timestamp=timestamp or datetime.now(timezone.utc),
        source=FeatureSource.DATASET,
        flow_id=flow_id,
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=src_port,
        dst_port=dst_port,
        protocol=6,
        packet_count=(
            FeatureValue(
                value=packet_count,
                status=FeatureStatus.AVAILABLE,
                source=FeatureSource.DATASET,
            )
            if packet_count is not None
            else None
        ),
        byte_count=(
            FeatureValue(
                value=byte_count,
                status=FeatureStatus.AVAILABLE,
                source=FeatureSource.DATASET,
            )
            if byte_count is not None
            else None
        ),
    )


def test_feature_extractor_contract():
    extractor = FakeFeatureExtractor()

    events = [
        make_event("flow-001"),
        make_event("flow-002"),
    ]

    features = extractor.extract(events)

    assert features["event_count"] == 2


def test_flow_count():
    events = [
        make_event("flow-001"),
        make_event("flow-002"),
        make_event("flow-003"),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["flow_count"] == 3


def test_packet_count():
    events = [
        make_event("flow-001", packet_count=10),
        make_event("flow-002", packet_count=20),
        make_event("flow-003", packet_count=30),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["packet_count"] == 60


def test_byte_count():
    events = [
        make_event("flow-001", byte_count=1000),
        make_event("flow-002", byte_count=2000),
        make_event("flow-003", byte_count=3000),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["byte_count"] == 6000


def test_packet_count_ignores_missing_values():
    events = [
        make_event("flow-001", packet_count=10),
        make_event("flow-002", packet_count=None),
        make_event("flow-003", packet_count=30),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["packet_count"] == 40


def test_byte_count_ignores_missing_values():
    events = [
        make_event("flow-001", byte_count=1000),
        make_event("flow-002", byte_count=None),
        make_event("flow-003", byte_count=3000),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["byte_count"] == 4000


def test_packet_rate():
    events = [
        make_event("flow-001", packet_count=100),
        make_event("flow-002", packet_count=200),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["packet_rate"] == 30.0


def test_byte_rate():
    events = [
        make_event("flow-001", byte_count=1000),
        make_event("flow-002", byte_count=3000),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["byte_rate"] == 400.0


def test_flow_rate():
    events = [
        make_event("flow-001"),
        make_event("flow-002"),
        make_event("flow-003"),
        make_event("flow-004"),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["flow_rate"] == 0.4


def test_rate_returns_none_when_value_is_missing():
    events = [
        make_event("flow-001", packet_count=None),
        make_event("flow-002", packet_count=None),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["packet_count"] is None
    assert features["packet_rate"] is None


def test_rate_rejects_zero_duration():
    events = [make_event("flow-001")]

    extractor = CoreTrafficFeatures()

    try:
        extractor.extract(
            events,
            FeatureWindow(duration_seconds=0),
        )
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert str(exc) == "Window duration must be greater than zero."


def test_unique_source_ips():
    events = [
        make_event("flow-001", src_ip="10.0.0.1"),
        make_event("flow-002", src_ip="10.0.0.2"),
        make_event("flow-003", src_ip="10.0.0.1"),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["unique_source_ips"] == 2


def test_unique_destination_ips():
    events = [
        make_event("flow-001", dst_ip="10.0.0.100"),
        make_event("flow-002", dst_ip="10.0.0.101"),
        make_event("flow-003", dst_ip="10.0.0.100"),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["unique_destination_ips"] == 2


def test_unique_source_ports_ignores_missing_ports():
    events = [
        make_event("flow-001", src_port=1234),
        make_event("flow-002", src_port=1234),
        make_event("flow-003", src_port=None),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["unique_source_ports"] == 1


def test_unique_destination_ports():
    events = [
        make_event("flow-001", dst_port=80),
        make_event("flow-002", dst_port=443),
        make_event("flow-003", dst_port=80),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["unique_destination_ports"] == 2
def test_tcp_syn_count():
    events = [
        make_event("flow-001"),
        make_event("flow-002"),
        make_event("flow-003"),
    ]

    events[0].tcp_syn_count = FeatureValue(
        value=10,
        status=FeatureStatus.AVAILABLE,
        source=FeatureSource.DATASET,
    )

    events[1].tcp_syn_count = FeatureValue(
        value=20,
        status=FeatureStatus.AVAILABLE,
        source=FeatureSource.DATASET,
    )

    events[2].tcp_syn_count = FeatureValue(
        value=5,
        status=FeatureStatus.AVAILABLE,
        source=FeatureSource.DATASET,
    )

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["tcp_syn_count"] == 35


def test_tcp_rst_count():
    events = [
        make_event("flow-001"),
        make_event("flow-002"),
        make_event("flow-003"),
    ]

    events[0].tcp_rst_count = FeatureValue(
        value=3,
        status=FeatureStatus.AVAILABLE,
        source=FeatureSource.DATASET,
    )

    events[1].tcp_rst_count = FeatureValue(
        value=7,
        status=FeatureStatus.AVAILABLE,
        source=FeatureSource.DATASET,
    )

    events[2].tcp_rst_count = FeatureValue(
        value=2,
        status=FeatureStatus.AVAILABLE,
        source=FeatureSource.DATASET,
    )

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["tcp_rst_count"] == 12


def test_tcp_syn_count_ignores_missing_values():
    events = [
        make_event("flow-001"),
        make_event("flow-002"),
        make_event("flow-003"),
    ]

    events[0].tcp_syn_count = FeatureValue(
        value=10,
        status=FeatureStatus.AVAILABLE,
        source=FeatureSource.DATASET,
    )

    events[1].tcp_syn_count = None

    events[2].tcp_syn_count = FeatureValue(
        value=5,
        status=FeatureStatus.AVAILABLE,
        source=FeatureSource.DATASET,
    )

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["tcp_syn_count"] == 15


def test_tcp_syn_count_is_none_when_unavailable():
    events = [
        make_event("flow-001"),
        make_event("flow-002"),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["tcp_syn_count"] is None
def test_iat_mean():
    events = [
        make_event(
            "flow-001",
            timestamp=datetime(
                2026,
                10,
                4,
                10,
                0,
                0,
                tzinfo=timezone.utc,
            ),
        ),
        make_event(
            "flow-002",
            timestamp=datetime(
                2026,
                10,
                4,
                10,
                0,
                0,
                500000,
                tzinfo=timezone.utc,
            ),
        ),
        make_event(
            "flow-003",
            timestamp=datetime(
                2026,
                10,
                4,
                10,
                0,
                1,
                tzinfo=timezone.utc,
            ),
        ),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["iat_mean"] == 0.5


def test_iat_std():
    events = [
        make_event(
            "flow-001",
            timestamp=datetime(
                2026,
                10,
                4,
                10,
                0,
                0,
                tzinfo=timezone.utc,
            ),
        ),
        make_event(
            "flow-002",
            timestamp=datetime(
                2026,
                10,
                4,
                10,
                0,
                0,
                500000,
                tzinfo=timezone.utc,
            ),
        ),
        make_event(
            "flow-003",
            timestamp=datetime(
                2026,
                10,
                4,
                10,
                0,
                1,
                tzinfo=timezone.utc,
            ),
        ),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["iat_std"] == 0.0


def test_iat_is_none_with_less_than_two_events():
    events = [
        make_event("flow-001"),
    ]

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["iat_mean"] is None
    assert features["iat_std"] is None
def test_iat_is_none_with_no_events():
    events = []

    extractor = CoreTrafficFeatures()

    features = extractor.extract(
        events,
        FeatureWindow(duration_seconds=10),
    )

    assert features["iat_mean"] is None
    assert features["iat_std"] is None