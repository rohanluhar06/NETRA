from schema.feature import FeatureSource, FeatureStatus, FeatureValue
from schema.event import NETRAEvent
from datetime import datetime, timezone

def test_available_zero_is_not_missing():
    feature = FeatureValue(
        value=0,
        status=FeatureStatus.AVAILABLE,
        source=FeatureSource.PCAP,
    )

    assert feature.value == 0
    assert feature.status == FeatureStatus.AVAILABLE


def test_missing_feature_has_no_value():
    feature = FeatureValue(
        value=None,
        status=FeatureStatus.MISSING,
        source=FeatureSource.NETFLOW,
    )

    assert feature.value is None
    assert feature.status == FeatureStatus.MISSING


def test_feature_source_is_preserved():
    feature = FeatureValue(
        value=12500,
        status=FeatureStatus.AVAILABLE,
        source=FeatureSource.PCAP,
    )

    assert feature.source == FeatureSource.PCAP

    from datetime import datetime, timezone



def test_netra_event_creation():
    event = NETRAEvent(
        timestamp=datetime.now(timezone.utc),
        source=FeatureSource.PCAP,
        flow_id="flow-001",
        src_ip="192.168.1.10",
        dst_ip="192.168.1.20",
        src_port=12345,
        dst_port=443,
        protocol=6,
        packet_count=FeatureValue(
            value=100,
            status=FeatureStatus.AVAILABLE,
            source=FeatureSource.PCAP,
        ),
        byte_count=FeatureValue(
            value=50000,
            status=FeatureStatus.AVAILABLE,
            source=FeatureSource.PCAP,
        ),
    )

    assert event.flow_id == "flow-001"
    assert event.protocol == 6
    assert event.packet_count.value == 100
    assert event.packet_count.status == FeatureStatus.AVAILABLE


def test_netra_event_preserves_missing_feature():
    event = NETRAEvent(
        timestamp=datetime.now(timezone.utc),
        source=FeatureSource.NETFLOW,
        flow_id="flow-002",
        src_ip="10.0.0.1",
        dst_ip="10.0.0.2",
        protocol=6,
        packet_count=FeatureValue(
            value=None,
            status=FeatureStatus.MISSING,
            source=FeatureSource.NETFLOW,
        ),
    )

    assert event.packet_count.value is None
    assert event.packet_count.status == FeatureStatus.MISSING