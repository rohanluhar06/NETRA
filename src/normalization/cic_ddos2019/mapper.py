from collections.abc import Mapping
from datetime import datetime

from normalization.base import DatasetNormalizer
from schema import FeatureSource, FeatureStatus, FeatureValue, NETRAEvent


class CICDDoS2019Mapper(DatasetNormalizer):
    """Maps CIC-DDoS2019-style rows into NETRA's canonical event schema."""

    def normalize(self, row: Mapping[str, object]) -> NETRAEvent:
        timestamp = datetime.fromisoformat(
            str(row["Timestamp"]).replace(" ", "T")
        )

        duration = FeatureValue(
            value=float(row["Flow Duration"]),
            status=FeatureStatus.AVAILABLE,
            source=FeatureSource.DATASET,
        )

        packet_count = FeatureValue(
            value=int(row["Total Fwd Packets"]),
            status=FeatureStatus.AVAILABLE,
            source=FeatureSource.DATASET,
        )

        byte_count = FeatureValue(
            value=float(row["Total Length of Fwd Packets"]),
            status=FeatureStatus.AVAILABLE,
            source=FeatureSource.DATASET,
        )

        return NETRAEvent(
            timestamp=timestamp,
            source=FeatureSource.DATASET,
            flow_id=str(row["Flow ID"]),
            src_ip=str(row["Source IP"]),
            dst_ip=str(row["Destination IP"]),
            src_port=int(row["Source Port"]),
            dst_port=int(row["Destination Port"]),
            protocol=int(row["Protocol"]),
            duration=duration,
            packet_count=packet_count,
            byte_count=byte_count,
        )