from datetime import datetime, timezone

from ingestion.base import IngestionAdapter
from schema import FeatureSource, NETRAEvent


class FakeIngestionAdapter(IngestionAdapter):
    def read(self):
        yield NETRAEvent(
            timestamp=datetime.now(timezone.utc),
            source=FeatureSource.DATASET,
            flow_id="test-flow-001",
            src_ip="192.168.1.10",
            dst_ip="192.168.1.20",
            protocol=6,
        )


def test_ingestion_adapter_returns_netra_events():
    adapter = FakeIngestionAdapter()

    events = list(adapter.read())

    assert len(events) == 1
    assert isinstance(events[0], NETRAEvent)
    assert events[0].flow_id == "test-flow-001"