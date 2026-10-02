from datetime import datetime, timezone

from schema import FeatureSource, NETRAEvent


def test_event_is_an_observation_not_a_detection():
    event = NETRAEvent(
        timestamp=datetime(2026, 10, 2, 10, 0, 0, tzinfo=timezone.utc),
        source=FeatureSource.DATASET,
        flow_id="flow-001",
        src_ip="10.0.0.1",
        dst_ip="10.0.0.2",
        protocol=17,
    )

    assert event.timestamp.second == 0
    assert event.flow_id == "flow-001"