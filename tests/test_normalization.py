from datetime import datetime, timezone

from normalization import DatasetNormalizer
from schema import FeatureSource, NETRAEvent


class FakeDatasetNormalizer(DatasetNormalizer):
    def normalize(self, row):
        return NETRAEvent(
            timestamp=datetime.now(timezone.utc),
            source=FeatureSource.DATASET,
            flow_id=str(row["flow_id"]),
            src_ip=str(row["src_ip"]),
            dst_ip=str(row["dst_ip"]),
            protocol=int(row["protocol"]),
        )


def test_dataset_normalizer_returns_netra_event():
    normalizer = FakeDatasetNormalizer()

    row = {
        "flow_id": "flow-001",
        "src_ip": "192.168.1.10",
        "dst_ip": "192.168.1.20",
        "protocol": "6",
    }

    event = normalizer.normalize(row)

    assert isinstance(event, NETRAEvent)
    assert event.flow_id == "flow-001"
    assert event.src_ip == "192.168.1.10"
    assert event.dst_ip == "192.168.1.20"
    assert event.protocol == 6