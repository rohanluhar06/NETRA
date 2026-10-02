from enum import Enum
from typing import Any

from pydantic import BaseModel


class FeatureStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    MISSING = "MISSING"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    INVALID = "INVALID"


class FeatureSource(str, Enum):
    PCAP = "PCAP"
    NETFLOW = "NETFLOW"
    IPFIX = "IPFIX"
    DATASET = "DATASET"
    ZEEK = "ZEEK"


class FeatureValue(BaseModel):
    value: Any | None = None
    status: FeatureStatus
    source: FeatureSource