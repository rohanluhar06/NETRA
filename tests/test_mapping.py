from normalization.mapping import FieldMapping


def test_field_mapping():
    mapping = FieldMapping(
        source_field="Source IP",
        netra_field="src_ip",
        description="Source IP address of the observed flow.",
    )

    assert mapping.source_field == "Source IP"
    assert mapping.netra_field == "src_ip"
    assert mapping.description == "Source IP address of the observed flow."
from normalization.cic_ddos2019 import CIC_DDOS2019_FIELD_MAPPINGS


def test_cic_ddos2019_mapping_contains_required_fields():
    source_fields = {
        mapping.source_field
        for mapping in CIC_DDOS2019_FIELD_MAPPINGS
    }

    assert "Timestamp" in source_fields
    assert "Flow ID" in source_fields
    assert "Source IP" in source_fields
    assert "Destination IP" in source_fields
    assert "Protocol" in source_fields