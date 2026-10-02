# NETRA — Deep Code Walkthrough (Steps 1 → 5)

> This document explains **every line of code** written so far in the NETRA project.
> It is meant to be read sequentially — each step builds on the previous one.

---

## Table of Contents

- [Step 1 — Project Planning & Architecture](#step-1--project-planning--architecture)
- [Step 2 — Project Foundation & Configuration](#step-2--project-foundation--configuration)
- [Step 3 — Canonical Schema](#step-3--canonical-schema)
- [Step 4 — Feature Availability Mask](#step-4--feature-availability-mask)
- [Step 5 — Ingestion Layer](#step-5--ingestion-layer)
- [Testing Foundation — Tests Across Steps 2–5](#testing-foundation--tests-across-steps-25)

---

---

# Step 1 — Project Planning & Architecture

## 1.1 What Problem NETRA Solves

Traditional network threat detection systems often assume complete visibility into network traffic. In the real world, this almost never happens:

- A **firewall** may only log source/destination IPs and ports — no packet payloads.
- A **NetFlow sensor** gives byte/packet counts but may not export TCP flags.
- A **unidirectional tap** only sees traffic going one way.
- A **cloud-hosted SIEM** may have gaps if the agent disconnects.

A common but potentially problematic approach is to replace unavailable telemetry with numerical defaults such as zero. NETRA explicitly distinguishes unavailable telemetry from an observed zero.

```
Missing packet count  ≠  0 packets
Missing TCP SYN count ≠  0 SYN packets
```

Filling with zero silently corrupts feature vectors and can cause detection models to make wrong decisions. NETRA's core principle is:

> **Missing ≠ Zero** — represent absence explicitly, route inference accordingly.

---

## 1.2 Architecture Pipeline (Planned)

```
Data Sources
  → Passive Read-Only Sensor
  → Ingestion          (src/ingestion)
  → Normalization      (src/normalization)
  → Feature Extraction (src/features)
  → Availability Mask  (src/availability)
  → Feature Router     (src/routing)
  → Threat Detection   (src/detectors)
  → Decision Engine    (src/decision)
  → Alert Engine       (src/alerts)
  → SOC Dashboard      (dashboard/)
```

## 1.3 Threat Classes Targeted

| Threat | Detector Path |
|---|---|
| DDoS | `src/detectors/ddos/` |
| Reconnaissance | `src/detectors/reconnaissance/` |
| C2 Beaconing | `src/detectors/c2/` |
| DGA Domains | `src/detectors/dga/` |
| DNS Tunneling | `src/detectors/dns_tunneling/` |
| Encrypted Malware | `src/detectors/encrypted_malware/` |
| Data Exfiltration | `src/detectors/exfiltration/` |

These threat classes were chosen based on their prevalence in enterprise network environments and the feasibility of detecting them from partial network telemetry. All detector subdirectories are currently stubs — detection logic is not yet implemented.

---

---

# Step 2 — Project Foundation & Configuration

## 2.1 `pyproject.toml` — Python Project Metadata

**File:** [`pyproject.toml`](pyproject.toml)

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "netra"
version = "0.1.0"
description = "Adaptive Threat Detection Under Partial Visibility"
requires-python = ">=3.11,<3.12"

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
addopts = "-ra"
```

### Why Every Line Matters

| Line | Purpose |
|---|---|
| `requires = ["setuptools>=68"]` | Uses modern setuptools that supports `pyproject.toml` natively without a `setup.py` |
| `build-backend = "setuptools.build_meta"` | Tells build tools (pip, uv) which backend to use to package this project |
| `name = "netra"` | Package name — used when installing via `pip install -e .` |
| `version = "0.1.0"` | Semantic versioning — 0.x means "not yet stable API" |
| `requires-python = ">=3.11,<3.12"` | Locked to Python 3.11. The test suite enforces this explicitly at runtime |
| `testpaths = ["tests"]` | Tells pytest to only look in the `tests/` folder |
| `pythonpath = ["src"]` | Adds `src/` to `sys.path` so tests can `import schema` directly without installing the package |
| `addopts = "-ra"` | Always show a summary of all test results (including skipped, xfailed) after a run |

---

## 2.2 `requirements.txt` — Runtime Dependencies

**File:** [`requirements.txt`](requirements.txt)

```
numpy>=1.24,<3
pandas>=2.0,<3
scikit-learn>=1.3,<2
xgboost>=2.0,<4
pydantic>=2,<3
pyyaml>=6,<7
confluent-kafka>=2.3,<3
pytest>=7,<10
```

### Why These Libraries

| Library | Role in NETRA |
|---|---|
| **numpy** | Core numerical arrays — feature vectors, entropy calculations, statistical moments |
| **pandas** | DataFrame-based batch processing of NetFlow/CSV records; time-windowed aggregations |
| **scikit-learn** | Feature scaling, classical ML classifiers (RF, SVM), evaluation metrics |
| **xgboost** | Gradient-boosted tree classifier. XGBoost's tree-based implementation supports missing feature values natively, which can be useful for NETRA detectors. However, NETRA does not rely on XGBoost alone to solve partial visibility — missing telemetry is explicitly represented and routed through NETRA's availability mechanism before detector inference |
| **pydantic v2** | Data validation and serialization for all schema models — runtime type checking with zero boilerplate |
| **pyyaml** | Loading `configs/config.yaml` at startup |
| **confluent-kafka** | Apache Kafka producer/consumer for real-time streaming pipeline |
| **pytest** | Test runner with fixtures and parametrize support |

---

## 2.3 `configs/config.yaml` — System Configuration

**File:** [`configs/config.yaml`](configs/config.yaml)

This is a 195-line YAML file that centralizes every tunable parameter in the system. Below are the most important sections explained.

> **Important:** The configuration values in this file are preliminary foundation parameters. They are not experimentally validated detection thresholds and must be tuned through later evaluation against real datasets.

### App Block
```yaml
app:
  name: "NETRA"
  version: "1.0.0"
  environment: "development"
  debug: true
```
Distinguishes development vs staging vs production environments. The `debug` flag controls verbose logging.

### Kafka Topics
```yaml
kafka:
  topics:
    raw: "netra.raw"
    normalized: "netra.normalized"
    features: "netra.features"
    alerts: "netra.alerts"
    deadletter: "netra.deadletter"
```
These 5 topics represent the **data pipeline stages** in Kafka:
1. `netra.raw` — raw events as they arrive from sensors
2. `netra.normalized` — after the normalization step (unified format)
3. `netra.features` — after feature extraction
4. `netra.alerts` — generated threat alerts
5. `netra.deadletter` — events that failed processing (for debugging)

The `deadletter` queue is a critical reliability mechanism — instead of silently dropping malformed records, they go here for inspection.

### Streaming Window Config
```yaml
streaming:
  window_size_seconds: 10
  stride_seconds: 1
  max_events_per_window: 100000
  watermark_delay_seconds: 5
  allowed_lateness_seconds: 2
```
- **10-second windows with 1-second stride** = sliding windows (overlap of 9 seconds). Designed for catching short-burst attacks like SYN floods.
- **watermark_delay_seconds: 5** = events up to 5 seconds late are still included in their correct window (handles network jitter).
- **allowed_lateness_seconds: 2** = after the watermark, wait 2 more seconds before finalizing the window.

These are initial design values and will require empirical tuning.

### Detector Thresholds
```yaml
detectors:
  ddos:
    packet_rate_threshold: 10000     # preliminary — not validated
    byte_rate_threshold: 10000000    # preliminary — not validated
    source_entropy_threshold: 8.0    # preliminary — not validated
    syn_rate_threshold: 5000         # preliminary — not validated
    min_confidence: 0.7              # preliminary — not validated
  c2:
    iat_cv_threshold: 0.1            # preliminary — not validated
    periodicity_threshold: 0.7       # preliminary — not validated
    dst_persistence_threshold: 0.8   # preliminary — not validated
    min_confidence: 0.7              # preliminary — not validated
```
Each detector has its own preliminary threshold set. These values are configuration placeholders and must be tuned through evaluation before they can be treated as reliable detection boundaries.

### Confidence Scoring Weights
```yaml
confidence:
  base_weight: 0.5
  availability_weight: 0.3
  evidence_weight: 0.2
```
The configuration contains preliminary weights for a future confidence engine. The actual confidence calculation has not yet been implemented or validated. These values indicate the intended design direction — weighting model output, feature availability, and raw evidence — but they are not active in the current codebase.

---

---

# Step 3 — Canonical Schema

The schema layer is the **foundation everything else sits on**. It defines what a "network event" looks like in NETRA's world, and how missing or unavailable data is represented.

---

## 3.1 `src/schema/feature.py` — The Building Blocks

**File:** [`src/schema/feature.py`](src/schema/feature.py)

```python
from enum import Enum
from typing import Any

from pydantic import BaseModel


class FeatureStatus(str, Enum):
    AVAILABLE      = "AVAILABLE"
    MISSING        = "MISSING"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    INVALID        = "INVALID"


class FeatureSource(str, Enum):
    PCAP    = "PCAP"
    NETFLOW = "NETFLOW"
    IPFIX   = "IPFIX"
    DATASET = "DATASET"
    ZEEK    = "ZEEK"


class FeatureValue(BaseModel):
    value:  Any | None = None
    status: FeatureStatus
    source: FeatureSource
```

### Deep Dive: `FeatureStatus`

This enum is the heart of the "missing ≠ zero" design. Four states instead of the usual two (present/absent):

| Status | Meaning | When It's Used |
|---|---|---|
| `AVAILABLE` | Feature exists and has a valid value | Normal case — sensor provided this data |
| `MISSING` | Feature should exist but wasn't provided | The exporter didn't include this field, sensor was offline, packet dropped |
| `NOT_APPLICABLE` | Feature literally cannot exist for this event type | Asking for TCP flags on a UDP packet; asking for DNS query on an HTTP flow |
| `INVALID` | Feature was provided but failed validation | Negative packet count, timestamp in the future, impossible port number |

The distinction between `MISSING` and `NOT_APPLICABLE` is critical:
- **MISSING** → the detector should try to infer, use proxy features, or downweight confidence
- **NOT_APPLICABLE** → the detector should completely ignore this feature path — it's structurally irrelevant

### Why `str, Enum` instead of just `Enum`?

```python
class FeatureStatus(str, Enum):
```

By inheriting from both `str` and `Enum`, the enum values serialize directly to strings in JSON/YAML without extra configuration. This matters because events will flow through Kafka (as JSON) and PostgreSQL — both need string representations.

### Deep Dive: `FeatureSource`

Tracks **where each feature value came from**, not just whether it's available. Five data source types:

| Source | Description |
|---|---|
| `PCAP` | Packet-level capture that can provide packet sizes, timing, headers, TCP flags, and potentially payload bytes depending on capture configuration. NETRA does not require payload inspection |
| `NETFLOW` | Cisco NetFlow v5/v9 — summarized flow records. TCP flags and other fields may or may not be available depending on the flow exporter and version |
| `IPFIX` | IETF standard version of NetFlow — more extensible, variable template-based fields |
| `DATASET` | Labeled dataset (CICIDS, NSL-KDD, etc.) — used for training and evaluation |
| `ZEEK` | Zeek/Bro IDS logs — structured logs with protocol-level parsing |

Feature availability depends on the actual telemetry source and its configuration — this is a core NETRA assumption. An adapter must declare what it can and cannot provide for each event.

### Deep Dive: `FeatureValue`

```python
class FeatureValue(BaseModel):
    value:  Any | None = None
    status: FeatureStatus
    source: FeatureSource
```

Every feature represented using `FeatureValue` carries its value, availability status, and source. This is a **tagged value** — not just a number, but a number with full metadata about what it is and where it came from.

- `value: Any | None` — the actual data: `float`, `int`, `str`, `list`, or `None`
- `status: FeatureStatus` — AVAILABLE/MISSING/NOT_APPLICABLE/INVALID (required)
- `source: FeatureSource` — which sensor produced this (required)

**Key design decision:** `value` defaults to `None` but `status` and `source` are **required**. This means you can never have a `FeatureValue` that doesn't tell you something about its state. Compare:

```python
# Common approach (potentially misleading):
packet_count = 0  # was this zero because nothing happened, or because data is missing?

# NETRA approach:
packet_count = FeatureValue(
    value=None,
    status=FeatureStatus.MISSING,
    source=FeatureSource.NETFLOW,
)
# Now we know: NetFlow was the source, and it didn't provide this field.
```

Pydantic v2 handles validation automatically — if you try to pass an invalid `FeatureStatus` string, it raises a `ValidationError` immediately.

---

## 3.2 `src/schema/event.py` — The Network Event Record

**File:** [`src/schema/event.py`](src/schema/event.py)

```python
from datetime import datetime

from pydantic import BaseModel, Field

from schema.feature import FeatureSource, FeatureStatus, FeatureValue


class NETRAEvent(BaseModel):
    timestamp:  datetime
    source:     FeatureSource

    flow_id:    str

    src_ip:     str
    dst_ip:     str

    src_port:   int | None = None
    dst_port:   int | None = None

    protocol:   int | None = None

    duration:      FeatureValue | None = None
    packet_count:  FeatureValue | None = None
    byte_count:    FeatureValue | None = None

    tcp_syn_count: FeatureValue | None = None
    tcp_rst_count: FeatureValue | None = None

    metadata: dict[str, object] = Field(default_factory=dict)
```

### Field-by-Field Explanation

#### Identity Fields (required by the current schema)
```python
timestamp: datetime
```
UTC timestamp of when the flow was observed/created. Using Python's `datetime` type means Pydantic auto-validates ISO 8601 strings and timezone-aware datetimes.

```python
source: FeatureSource
```
The top-level source of this event (PCAP, NETFLOW, etc.). Every event declares where it came from.

```python
flow_id: str
```
A unique identifier for this network flow. Enables correlation across time windows — multiple events from the same flow can be linked by `flow_id`.

#### Network Identity Fields (required by the current schema)
```python
src_ip: str
dst_ip: str
```
Source and destination IP addresses. Required by the current canonical schema. Individual adapters must determine whether their specific source can reliably provide these fields. Stored as strings to support both IPv4 (`"192.168.1.1"`) and IPv6 (`"2001:db8::1"`).

#### Optional Simple Fields
```python
src_port: int | None = None
dst_port: int | None = None
protocol: int | None = None
```
These use `int | None` (not `FeatureValue`) because they are **structural metadata**, not ML features that require availability tracking at this level. If a port is unknown, `None` is unambiguous.

- `protocol` uses the IANA protocol number: 6=TCP, 17=UDP, 1=ICMP, etc.

#### ML Feature Fields (FeatureValue)
```python
duration:      FeatureValue | None = None
packet_count:  FeatureValue | None = None
byte_count:    FeatureValue | None = None
tcp_syn_count: FeatureValue | None = None
tcp_rst_count: FeatureValue | None = None
```
These are the fields that will feed into ML models. They use `FeatureValue` to carry the availability status alongside the number.

- `duration` — flow duration in seconds. Can be directly available from flow-oriented telemetry (NetFlow, IPFIX) or derived from packet timestamps after flow reconstruction.
- `packet_count` — total packets in the flow. Available from NetFlow; countable from PCAP.
- `byte_count` — total bytes. Available from NetFlow; sum of packet sizes from PCAP.
- `tcp_syn_count` — number of SYN packets (critical for SYN flood / DDoS detection). Availability depends on the flow format/exporter.
- `tcp_rst_count` — number of RST packets (useful for port scan detection). Availability depends on the flow format/exporter.

#### Metadata Escape Hatch
```python
metadata: dict[str, object] = Field(default_factory=dict)
```
A flexible dictionary for any fields that don't fit the fixed schema:
- DNS query strings
- HTTP User-Agent strings
- JA3 TLS fingerprints
- Custom sensor tags

`default_factory=dict` means each event gets its **own empty dict** (not a shared mutable default — a common Python bug avoided here).

### Why Pydantic v2 for This?

1. **Automatic validation** — invalid types raise `ValidationError` at event creation time, not silently later in the pipeline.
2. **`.model_dump()`** — converts the entire event to a dict/JSON for Kafka serialization.
3. **`.model_validate()`** — deserializes from dict (Kafka consumer → Python object).
4. **Schema generation** — can auto-generate JSON Schema for documentation.

---

## 3.3 `src/schema/__init__.py` — Public API of the Schema Package

**File:** [`src/schema/__init__.py`](src/schema/__init__.py)

```python
from schema.event import NETRAEvent
from schema.feature import FeatureSource, FeatureStatus, FeatureValue

__all__ = [
    "NETRAEvent",
    "FeatureSource",
    "FeatureStatus",
    "FeatureValue",
]
```

This file does two things:

1. **Re-exports** — consumers can write `from schema import NETRAEvent` instead of `from schema.event import NETRAEvent`. Cleaner import paths.
2. **`__all__`** — explicitly declares the public surface. If someone does `from schema import *`, they only get these 4 names. Prevents accidental leakage of internal helpers.

---

---

# Step 4 — Feature Availability Mask

## 4.1 `src/availability/mask.py` — The Feature Availability Mask

**File:** [`src/availability/mask.py`](src/availability/mask.py)

```python
from schema.feature import FeatureStatus


class FeatureAvailabilityMask:
    """Tracks the availability status of NETRA features."""

    def __init__(self) -> None:
        self._features: dict[str, FeatureStatus] = {}

    def set_status(self, feature_name: str, status: FeatureStatus) -> None:
        self._features[feature_name] = status

    def get_status(self, feature_name: str) -> FeatureStatus | None:
        return self._features.get(feature_name)

    def is_available(self, feature_name: str) -> bool:
        return self.get_status(feature_name) == FeatureStatus.AVAILABLE

    def is_missing(self, feature_name: str) -> bool:
        return self.get_status(feature_name) == FeatureStatus.MISSING

    def as_dict(self) -> dict[str, FeatureStatus]:
        return self._features.copy()
```

### What Is a Feature Availability Mask?

After ingestion and feature extraction, NETRA needs a **consolidated snapshot** of what features are available for a given event or time window. The `FeatureAvailabilityMask` is that snapshot — a dictionary mapping feature names to their availability status.

Think of it as a **checklist** that the Feature Router (not yet implemented) will consult before deciding which detector to invoke:

```
packet_rate   → AVAILABLE
iat_mean      → MISSING         ← timing info not available from this source
dns_entropy   → NOT_APPLICABLE  ← this is not DNS traffic
tcp_flags     → INVALID         ← malformed flag field from sensor
```

### Method-by-Method Explanation

#### `__init__`
```python
def __init__(self) -> None:
    self._features: dict[str, FeatureStatus] = {}
```
- `_features` is a **private** dict (underscore prefix = convention for internal use).
- Type annotation `dict[str, FeatureStatus]` documents exactly what goes in.
- Starts empty — statuses are populated as features are processed.

#### `set_status`
```python
def set_status(self, feature_name: str, status: FeatureStatus) -> None:
    self._features[feature_name] = status
```
Simple setter. The `-> None` return hint makes it explicit this is a mutation-only operation.

Feature names are **free-form strings** like `"packet_rate"`, `"iat_mean"`, `"dns_entropy"` — not an enum, deliberately, because the feature space will grow and different detectors use different naming conventions.

#### `get_status`
```python
def get_status(self, feature_name: str) -> FeatureStatus | None:
    return self._features.get(feature_name)
```
Uses `.get()` (not `[]`) so it returns `None` for unknown features instead of raising `KeyError`. The return type `FeatureStatus | None` is honest — if you ask about a feature that was never set, you get `None`, not a crash.

#### `is_available` and `is_missing`
```python
def is_available(self, feature_name: str) -> bool:
    return self.get_status(feature_name) == FeatureStatus.AVAILABLE

def is_missing(self, feature_name: str) -> bool:
    return self.get_status(feature_name) == FeatureStatus.MISSING
```
Convenience predicates that make the calling code read like English:

```python
# Without helpers:
if mask.get_status("packet_rate") == FeatureStatus.AVAILABLE:

# With helpers:
if mask.is_available("packet_rate"):
```

Important: these return `False` for **unknown features** (feature name not in the dict). `is_available("never_set")` → False. `is_missing("never_set")` → False. Neither is True for something that was never registered — which is semantically correct.

#### `as_dict`
```python
def as_dict(self) -> dict[str, FeatureStatus]:
    return self._features.copy()
```
Returns a **shallow copy** of the internal dict. The `.copy()` is critical — it prevents callers from mutating the mask's internal state by modifying the returned dict. This is defensive programming.

### Role in the Full Pipeline

The Feature Router (not yet implemented) will use this mask to make routing decisions based on **detector-specific minimum feature requirements**. Detection does not depend on a universal percentage threshold — instead, each detector defines which features it needs to produce a useful output. For example:

```
C2 detector minimum required features:
  → iat_mean (inter-arrival timing)
  → periodicity score
  → destination persistence

If those are MISSING/INVALID, the C2 detector may return UNKNOWN or INSUFFICIENT_EVIDENCE
even if many other unrelated features are AVAILABLE.
```

The future confidence engine can use availability information as one input when estimating confidence. The exact calculation will be determined and validated during the confidence engine implementation.

---

---

# Step 5 — Ingestion Layer

## 5.1 `src/ingestion/base.py` — The Ingestion Contract

**File:** [`src/ingestion/base.py`](src/ingestion/base.py)

```python
from abc import ABC, abstractmethod
from collections.abc import Iterator

from schema import NETRAEvent


class IngestionAdapter(ABC):
    """Base contract for all NETRA ingestion adapters."""

    @abstractmethod
    def read(self) -> Iterator[NETRAEvent]:
        """Read source data and yield normalized NETRA events."""
        raise NotImplementedError
```

### What is an Abstract Base Class?

`ABC` (Abstract Base Class) defines a **contract** — a guarantee that any class inheriting from `IngestionAdapter` must implement `read()`. If a subclass forgets to implement it, Python raises `TypeError` when you try to instantiate it:

```python
class BrokenAdapter(IngestionAdapter):
    pass  # forgot to implement read()

adapter = BrokenAdapter()
# TypeError: Can't instantiate abstract class BrokenAdapter
# without an implementation for abstract method 'read'
```

### Why `Iterator[NETRAEvent]`?

The return type `Iterator[NETRAEvent]` means `read()` is designed as a **generator** — it yields one event at a time instead of loading all events into memory at once.

This is essential for production use:
- A PCAP file can be hundreds of gigabytes
- A CSV export can have millions of rows
- A Kafka stream is infinite

The iterator design prevents the ingestion layer from loading the entire source into memory. Memory usage is therefore bounded by the currently processed data and downstream state rather than the total dataset size.

### Current vs Future Architecture

The current `CSVReader` (below) is a **low-level ingestion primitive** that reads raw rows as plain dictionaries. It is not yet a full `IngestionAdapter`. The intended architecture separates concerns into three layers:

```
Raw source file
  → CSVReader          ← low-level I/O, returns dict[str, Any]
  → Dataset Mapper     ← field name translation (future)
  → Normalization      ← type casting, unit normalization (future)
  → NETRAEvent         ← canonical format
```

A future `CSVAdapter` class will implement `IngestionAdapter` by combining the reader with dataset-specific field mapping to produce `NETRAEvent` objects. The `IngestionAdapter` base class defines the final output contract that this assembled pipeline must meet.

### The Adapter Pattern

This follows the classic **Adapter design pattern** — each data source (CSV, PCAP, NetFlow, IPFIX, Zeek) gets its own adapter class that:
1. Knows how to read that specific format
2. Translates it into `NETRAEvent` objects
3. Presents a **uniform interface** to the rest of the system

Future adapters to implement:
```
IngestionAdapter
├── CSVAdapter         ← partially started (CSVReader exists)
├── PCAPAdapter        ← stub
├── NetFlowAdapter     ← stub
├── IPFIXAdapter       ← stub
└── ZeekAdapter        ← stub
```

---

## 5.2 `src/ingestion/csv/adapter.py` — The CSV Reader

**File:** [`src/ingestion/csv/adapter.py`](src/ingestion/csv/adapter.py)

```python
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
```

### Why `CSVReader` vs a Full `IngestionAdapter`?

`CSVReader` is a **low-level primitive** — it reads raw rows as dictionaries with no field mapping or type conversion. The eventual `CSVAdapter` (which will implement `IngestionAdapter`) will use `CSVReader` internally and translate those raw dicts into `NETRAEvent` objects, applying field mapping and `FeatureValue` wrapping.

This two-layer design separates concerns:
- `CSVReader` — I/O only, no business logic
- `CSVAdapter` (future) — field mapping, validation, `FeatureValue` creation

### `__init__` — The Constructor

```python
def __init__(self, file_path: str | Path) -> None:
    self.file_path = Path(file_path)
```

- Accepts **either** a string path (`"data/flows.csv"`) or a `pathlib.Path` object.
- Always converts to `Path` internally using `Path(file_path)`. This is idiomatic modern Python — `pathlib.Path` is safer and more cross-platform than string manipulation.
- File is **not opened** in the constructor. Opening is deferred to `read_rows()`. This means creating a `CSVReader` object is safe even if the file doesn't exist yet.

### `read_rows` — The Core Method

```python
def read_rows(self) -> Iterator[dict[str, Any]]:
    with self.file_path.open(
        mode="r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(file)

        for row in reader:
            yield dict(row)
```

#### The `open()` Parameters

```python
mode="r"
```
Read-only. NETRA is a **passive, read-only sensor** — it never modifies the source data.

```python
encoding="utf-8-sig"
```
`utf-8-sig` handles the **BOM (Byte Order Mark)** that Microsoft Excel and Windows tools add to the beginning of UTF-8 CSV files. Without this, the first column header in Excel-exported CSVs gets a `\ufeff` prefix. `utf-8-sig` strips it automatically.

```python
newline=""
```
Per the Python `csv` module documentation, you must open files with `newline=""` when using `csv.reader` or `csv.DictReader`. This prevents the universal newline translation from interfering with the CSV parser's own newline handling (important for CSVs with quoted fields containing embedded newlines).

#### `csv.DictReader`

```python
reader = csv.DictReader(file)
```
`DictReader` reads each row as a dict where keys are the column headers from the first row. So a CSV:

```
timestamp,src_ip,dst_ip,protocol
2026-10-02T10:00:00Z,10.0.0.1,10.0.0.2,6
```

Becomes: `{"timestamp": "2026-10-02T10:00:00Z", "src_ip": "10.0.0.1", "dst_ip": "10.0.0.2", "protocol": "6"}`

Note: all values are **strings** — type conversion happens in the adapter layer above.

#### The Generator Pattern

```python
for row in reader:
    yield dict(row)
```

`yield` turns `read_rows()` into a **generator function**. Instead of reading the entire file and returning a list, it reads one row at a time and yields it. The `with` block stays open while iteration is in progress and closes automatically when iteration is done or abandoned.

`dict(row)` converts the `DictReader` row object into a plain Python dict — cleaner for downstream processing.

---

---

# Testing Foundation — Tests Across Steps 2–5

Testing in NETRA was performed **alongside implementation** of each step — not as a separate architectural layer. Each module has corresponding tests that were written as part of the same implementation increment.

All currently implemented automated tests pass. This does not represent final system validation or ML performance evaluation.

---

## `tests/test_smoke.py` — Environment Sanity Check

**File:** [`tests/test_smoke.py`](tests/test_smoke.py)

```python
import sys


def test_python_version():
    assert sys.version_info[:2] == (3, 11)


def test_core_imports():
    import pydantic
    import pandas
    import numpy
    import sklearn
    import xgboost
    import yaml
```

### Why Smoke Tests?

Smoke tests are the **simplest possible tests** — they verify the environment is set up correctly before running anything real.

`test_python_version` — ensures the project is running under the required Python 3.11 environment. Using an unsupported Python version can cause syntax, typing, dependency, or runtime compatibility problems.

`test_core_imports` — verifies all major dependencies are installed. If `pip install` failed or the wrong venv is active, this test fails immediately with `ImportError` rather than a cryptic error deep in the pipeline.

---

## `tests/test_schema.py` — Schema Correctness (Step 3 Tests)

**File:** [`tests/test_schema.py`](tests/test_schema.py)

### Test 1: `test_available_zero_is_not_missing`
```python
def test_available_zero_is_not_missing():
    feature = FeatureValue(
        value=0,
        status=FeatureStatus.AVAILABLE,
        source=FeatureSource.PCAP,
    )

    assert feature.value == 0
    assert feature.status == FeatureStatus.AVAILABLE
```
**The most important test in the project.** Directly validates the core design principle:
- A packet count of **0** with status **AVAILABLE** means "we observed zero packets" (e.g., an idle flow).
- This is completely different from MISSING (the sensor didn't give us a count).
- The test proves `value=0` and `status=AVAILABLE` coexist correctly — Pydantic doesn't overwrite one with the other.

### Test 2: `test_missing_feature_has_no_value`
```python
def test_missing_feature_has_no_value():
    feature = FeatureValue(
        value=None,
        status=FeatureStatus.MISSING,
        source=FeatureSource.NETFLOW,
    )

    assert feature.value is None
    assert feature.status == FeatureStatus.MISSING
```
Validates the MISSING state — `value=None` and `status=MISSING` are stored correctly. Uses `is None` (identity check) not `== None` (equality check) — the Pythonic way.

### Test 3: `test_feature_source_is_preserved`
```python
def test_feature_source_is_preserved():
    feature = FeatureValue(
        value=12500,
        status=FeatureStatus.AVAILABLE,
        source=FeatureSource.PCAP,
    )

    assert feature.source == FeatureSource.PCAP
```
Verifies that `source` is stored and retrievable — provenance tracking works.

### Test 4: `test_netra_event_creation`
```python
def test_netra_event_creation():
    event = NETRAEvent(
        timestamp=datetime.now(timezone.utc),
        source=FeatureSource.PCAP,
        flow_id="flow-001",
        src_ip="192.168.1.10",
        dst_ip="192.168.1.20",
        src_port=12345,
        dst_port=443,
        protocol=6,
        packet_count=FeatureValue(
            value=100,
            status=FeatureStatus.AVAILABLE,
            source=FeatureSource.PCAP,
        ),
        byte_count=FeatureValue(
            value=50000,
            status=FeatureStatus.AVAILABLE,
            source=FeatureSource.PCAP,
        ),
    )

    assert event.flow_id == "flow-001"
    assert event.protocol == 6
    assert event.packet_count.value == 100
    assert event.packet_count.status == FeatureStatus.AVAILABLE
```
Creates a full realistic event and verifies field access works correctly, including nested `FeatureValue` access via `event.packet_count.value`.

### Test 5: `test_netra_event_preserves_missing_feature`
```python
def test_netra_event_preserves_missing_feature():
    event = NETRAEvent(
        timestamp=datetime.now(timezone.utc),
        source=FeatureSource.NETFLOW,
        flow_id="flow-002",
        src_ip="10.0.0.1",
        dst_ip="10.0.0.2",
        protocol=6,
        packet_count=FeatureValue(
            value=None,
            status=FeatureStatus.MISSING,
            source=FeatureSource.NETFLOW,
        ),
    )

    assert event.packet_count.value is None
    assert event.packet_count.status == FeatureStatus.MISSING
```
Verifies that a NetFlow event with a MISSING feature round-trips correctly through `NETRAEvent`. Also tests that `byte_count`, `duration`, `tcp_syn_count`, `tcp_rst_count` (all not provided) silently default to `None` without error.

---

## `tests/test_availability.py` — Mask Correctness (Step 4 Tests)

**File:** [`tests/test_availability.py`](tests/test_availability.py)

### Test 1: `test_set_and_get_feature_status`
```python
def test_set_and_get_feature_status():
    mask = FeatureAvailabilityMask()
    mask.set_status("packet_rate", FeatureStatus.AVAILABLE)
    assert mask.get_status("packet_rate") == FeatureStatus.AVAILABLE
```
Basic round-trip: set a status, get it back.

### Test 2: `test_missing_feature_is_not_available`
```python
def test_missing_feature_is_not_available():
    mask = FeatureAvailabilityMask()
    mask.set_status("iat_mean", FeatureStatus.MISSING)
    assert mask.is_missing("iat_mean")
    assert not mask.is_available("iat_mean")
```
Critically verifies the **mutual exclusivity** of predicates — a MISSING feature is not AVAILABLE, and vice versa.

### Test 3: `test_availability_mask_preserves_multiple_statuses`
```python
def test_availability_mask_preserves_multiple_statuses():
    mask = FeatureAvailabilityMask()
    mask.set_status("packet_rate", FeatureStatus.AVAILABLE)
    mask.set_status("iat_mean", FeatureStatus.MISSING)
    mask.set_status("dns_entropy", FeatureStatus.NOT_APPLICABLE)
    mask.set_status("tcp_syn_count", FeatureStatus.INVALID)

    statuses = mask.as_dict()

    assert statuses["packet_rate"] == FeatureStatus.AVAILABLE
    assert statuses["iat_mean"] == FeatureStatus.MISSING
    assert statuses["dns_entropy"] == FeatureStatus.NOT_APPLICABLE
    assert statuses["tcp_syn_count"] == FeatureStatus.INVALID
```
Tests all four status types simultaneously. Validates `as_dict()` returns all statuses correctly and that features don't overwrite each other.

---

## `tests/test_csv_reader.py` — CSV Reading (Step 5 Tests)

**File:** [`tests/test_csv_reader.py`](tests/test_csv_reader.py)

```python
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
```

Uses `tmp_path` — a **pytest built-in fixture** that provides a temporary directory unique to each test run. The directory is automatically cleaned up after the test. This means the test doesn't need any real CSV files on disk.

Key assertions:
- `len(rows) == 2` — both data rows were read (the header row was consumed by `DictReader`, not yielded)
- `rows[0]["protocol"] == "6"` — note this is the **string** `"6"`, not integer `6`. CSV has no types — everything is a string until explicitly converted by the adapter layer above.

---

## `tests/test_ingestion.py` — Ingestion Contract (Step 5 Tests)

**File:** [`tests/test_ingestion.py`](tests/test_ingestion.py)

```python
class FakeIngestionAdapter(IngestionAdapter):
    def read(self):
        yield NETRAEvent(
            timestamp=datetime.now(timezone.utc),
            source=FeatureSource.DATASET,
            flow_id="test-flow-001",
            src_ip="192.168.1.10",
            dst_ip="192.168.1.20",
            protocol=6,
        )


def test_ingestion_adapter_returns_netra_events():
    adapter = FakeIngestionAdapter()
    events = list(adapter.read())

    assert len(events) == 1
    assert isinstance(events[0], NETRAEvent)
    assert events[0].flow_id == "test-flow-001"
```

### The `FakeIngestionAdapter` Pattern

Instead of testing with a real file or network connection, the test creates a **fake adapter** that returns known events. This is the **test double / stub** pattern.

`FakeIngestionAdapter` proves three things:
1. `IngestionAdapter` can be subclassed (it's not accidentally `final`)
2. A subclass that implements `read()` can be instantiated (abstract class constraint satisfied)
3. The yielded objects are valid `NETRAEvent` instances (passes Pydantic validation)

`isinstance(events[0], NETRAEvent)` — checks the actual type, not just duck-typing. Ensures the adapter really returned a `NETRAEvent` and not some dict or generic object.

---

---

## Summary: What Has Been Built

```
NETRA Foundation
│
├── Step 1 — Project Planning
│   ├── Architecture decisions
│   ├── Threat class selection
│   └── Pipeline design
│
├── Step 2 — Project Foundation
│   ├── pyproject.toml       — Python package + pytest config
│   ├── requirements.txt     — 8 pinned dependencies
│   └── configs/config.yaml  — 195 lines of preliminary config
│
├── Step 3 — Canonical Schema      ← Core "Missing ≠ Zero" Design
│   ├── FeatureStatus        — 4-state availability enum
│   ├── FeatureSource        — 5-source provenance tracking
│   ├── FeatureValue         — Tagged value with status + source
│   └── NETRAEvent           — Complete network event model
│
├── Step 4 — Feature Availability Mask
│   └── FeatureAvailabilityMask — Per-event feature status tracker
│
└── Step 5 — Ingestion Layer
    ├── IngestionAdapter     — Abstract base contract
    └── CSVReader            — Low-level CSV row iterator (not yet a full adapter)
```

**Tests written alongside Steps 2–5 (all currently passing):**
```
tests/test_smoke.py        — 2 tests  (Step 2: environment sanity)
tests/test_schema.py       — 5 tests  (Step 3: schema semantics)
tests/test_availability.py — 3 tests  (Step 4: mask behavior)
tests/test_csv_reader.py   — 1 test   (Step 5: CSV I/O)
tests/test_ingestion.py    — 1 test   (Step 5: adapter contract)
```

**Next to build:**
- `CSVAdapter` implementing `IngestionAdapter` with field mapping and `FeatureValue` wrapping
- `src/normalization/` — unified field name normalization
- `src/features/` — feature extraction (entropy, IAT, rates)
- `src/detectors/` — 7 threat-specific detection modules
- `src/routing/` — Feature Router using the Availability Mask
- `src/decision/` — final verdict combining detector outputs
- `src/alerts/` — alert generation and deduplication
- `dashboard/` — Streamlit SOC interface
