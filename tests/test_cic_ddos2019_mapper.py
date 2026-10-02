from pathlib import Path

from ingestion.csv.adapter import CSVReader
from normalization.cic_ddos2019 import CICDDoS2019Mapper
from schema import FeatureStatus, NETRAEvent


def test_cic_ddos2019_mapper():
    csv_file = Path("tests/fixtures/cic_ddos2019_sample.csv")

    reader = CSVReader(csv_file)
    mapper = CICDDoS2019Mapper()

    row = next(reader.read_rows())
    event = mapper.normalize(row)

    assert isinstance(event, NETRAEvent)

    assert event.flow_id == "flow-001"
    assert event.src_ip == "10.0.0.1"
    assert event.dst_ip == "10.0.0.100"

    assert event.src_port == 12345
    assert event.dst_port == 80
    assert event.protocol == 6

    assert event.duration is not None
    assert event.duration.value == 1000000
    assert event.duration.status == FeatureStatus.AVAILABLE

    assert event.packet_count is not None
    assert event.packet_count.value == 100

    assert event.byte_count is not None
    assert event.byte_count.value == 8000