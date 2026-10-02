from collections.abc import Mapping
from datetime import datetime

from normalization.base import DatasetNormalizer
from schema import FeatureSource, FeatureStatus, FeatureValue, NETRAEvent


class CICDDoS2019Mapper(DatasetNormalizer):
    """Maps CIC-DDoS2019-style rows into NETRA's canonical event schema."""

    @staticmethod
    def _parse_timestamp(value: object) -> datetime:
        if value is None:
            raise ValueError("Timestamp is required")

        text = str(value).strip()

        if not text:
            raise ValueError("Timestamp is empty")

        return datetime.fromisoformat(text.replace(" ", "T"))

    @staticmethod
    def _parse_required_string(value: object, field_name: str) -> str:
        if value is None:
            raise ValueError(f"{field_name} is required")

        text = str(value).strip()

        if not text:
            raise ValueError(f"{field_name} is empty")

        return text

    @staticmethod
    def _parse_int(value: object, field_name: str) -> int:
        if value is None:
            raise ValueError(f"{field_name} is required")

        text = str(value).strip()

        if not text:
            raise ValueError(f"{field_name} is empty")

        return int(float(text))

    @staticmethod
    def _parse_float(value: object, field_name: str) -> float:
        if value is None:
            raise ValueError(f"{field_name} is required")

        text = str(value).strip()

        if not text:
            raise ValueError(f"{field_name} is empty")

        return float(text)

    def normalize(self, row: Mapping[str, object]) -> NETRAEvent:
        timestamp = self._parse_timestamp(row["Timestamp"])

        flow_id = self._parse_required_string(
            row["Flow ID"],
            "Flow ID",
        )

        src_ip = self._parse_required_string(
            row["Source IP"],
            "Source IP",
        )

        dst_ip = self._parse_required_string(
            row["Destination IP"],
            "Destination IP",
        )

        src_port = self._parse_int(
            row["Source Port"],
            "Source Port",
        )

        dst_port = self._parse_int(
            row["Destination Port"],
            "Destination Port",
        )

        protocol = self._parse_int(
            row["Protocol"],
            "Protocol",
        )

        duration = FeatureValue(
            value=self._parse_float(
                row["Flow Duration"],
                "Flow Duration",
            ),
            status=FeatureStatus.AVAILABLE,
            source=FeatureSource.DATASET,
        )

        packet_count = FeatureValue(
            value=self._parse_int(
                row["Total Fwd Packets"],
                "Total Fwd Packets",
            ),
            status=FeatureStatus.AVAILABLE,
            source=FeatureSource.DATASET,
        )

        byte_count = FeatureValue(
            value=self._parse_float(
                row["Total Length of Fwd Packets"],
                "Total Length of Fwd Packets",
            ),
            status=FeatureStatus.AVAILABLE,
            source=FeatureSource.DATASET,
        )

        return NETRAEvent(
            timestamp=timestamp,
            source=FeatureSource.DATASET,
            flow_id=flow_id,
            src_ip=src_ip,
            dst_ip=dst_ip,
            src_port=src_port,
            dst_port=dst_port,
            protocol=protocol,
            duration=duration,
            packet_count=packet_count,
            byte_count=byte_count,
        )