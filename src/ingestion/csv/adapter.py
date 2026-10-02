import csv
from collections.abc import Iterator
from pathlib import Path
from typing import Any


class CSVReader:
    """Incrementally reads rows from a CSV file."""

    def __init__(self, file_path: str | Path) -> None:
        self.file_path = Path(file_path)

    def read_rows(self) -> Iterator[dict[str, Any]]:
        with self.file_path.open(
            mode="r",
            encoding="utf-8-sig",
            newline="",
        ) as file:
            reader = csv.DictReader(file)

            for row in reader:
                yield dict(row)