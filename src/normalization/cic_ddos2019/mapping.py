from normalization.mapping import FieldMapping


CIC_DDOS2019_FIELD_MAPPINGS = (
    FieldMapping(
        source_field="Timestamp",
        netra_field="timestamp",
        description="Primary observation timestamp of the flow record.",
    ),
    FieldMapping(
        source_field="Flow ID",
        netra_field="flow_id",
        description="Source flow identifier.",
    ),
    FieldMapping(
        source_field="Source IP",
        netra_field="src_ip",
        description="Source IP address.",
    ),
    FieldMapping(
        source_field="Destination IP",
        netra_field="dst_ip",
        description="Destination IP address.",
    ),
    FieldMapping(
        source_field="Source Port",
        netra_field="src_port",
        description="Source transport-layer port.",
    ),
    FieldMapping(
        source_field="Destination Port",
        netra_field="dst_port",
        description="Destination transport-layer port.",
    ),
    FieldMapping(
        source_field="Protocol",
        netra_field="protocol",
        description="Transport/network protocol identifier.",
    ),
    FieldMapping(
        source_field="Flow Duration",
        netra_field="duration",
        description="Duration reported by the source flow record.",
    ),
    FieldMapping(
        source_field="Total Fwd Packets",
        netra_field="packet_count",
        description=(
            "Forward packet count represented by this source-specific "
            "mapping."
        ),
    ),
    FieldMapping(
        source_field="Total Length of Fwd Packets",
        netra_field="byte_count",
        description=(
            "Forward byte count represented by this source-specific mapping."
        ),
    ),
)