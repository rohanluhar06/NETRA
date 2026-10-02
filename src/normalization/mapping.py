from dataclasses import dataclass


@dataclass(frozen=True)
class FieldMapping:
    """Describes how a source field maps into a NETRA concept."""

    source_field: str
    netra_field: str
    description: str