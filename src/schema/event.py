from datetime import datetime

from pydantic import BaseModel, Field

from schema.feature import FeatureSource, FeatureStatus, FeatureValue


class NETRAEvent(BaseModel):
    timestamp: datetime
    source: FeatureSource

    flow_id: str

    src_ip: str
    dst_ip: str

    src_port: int | None = None
    dst_port: int | None = None

    protocol: int | None = None

    duration: FeatureValue | None = None
    packet_count: FeatureValue | None = None
    byte_count: FeatureValue | None = None

    iat_mean: FeatureValue | None = None
    iat_std: FeatureValue | None = None

    tcp_syn_count: FeatureValue | None = None
    tcp_rst_count: FeatureValue | None = None

    metadata: dict[str, object] = Field(default_factory=dict)