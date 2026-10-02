from pathlib import Path

from ingestion.csv.adapter import CSVReader


def test_csv_reader_reads_rows(tmp_path: Path):
    csv_file = tmp_path / "sample.csv"

    csv_file.write_text(
        "timestamp,src_ip,dst_ip,protocol\n"
        "2026-10-02T10:00:00Z,10.0.0.1,10.0.0.2,6\n"
        "2026-10-02T10:00:01Z,10.0.0.3,10.0.0.4,17\n",
        encoding="utf-8",
    )

    reader = CSVReader(csv_file)

    rows = list(reader.read_rows())

    assert len(rows) == 2
    assert rows[0]["src_ip"] == "10.0.0.1"
    assert rows[0]["protocol"] == "6"
    assert rows[1]["protocol"] == "17"