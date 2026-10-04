from datetime import datetime, timedelta, timezone

import pytest

from temporal import TemporalWindowConfig
from temporal.window import RollingWindowEngine
from schema import FeatureSource, NETRAEvent


def make_event(
    flow_id: str,
    timestamp: datetime,
) -> NETRAEvent:
    return NETRAEvent(
        timestamp=timestamp,
        source=FeatureSource.DATASET,
        flow_id=flow_id,
        src_ip="10.0.0.1",
        dst_ip="10.0.0.100",
        src_port=12345,
        dst_port=80,
        protocol=6,
    )


def test_default_temporal_window_configuration():
    config = TemporalWindowConfig()

    assert config.window_seconds == 10.0
    assert config.stride_seconds == 1.0


def test_custom_temporal_window_configuration():
    config = TemporalWindowConfig(
        window_seconds=20.0,
        stride_seconds=5.0,
    )

    assert config.window_seconds == 20.0
    assert config.stride_seconds == 5.0


def test_window_duration_must_be_positive():
    with pytest.raises(ValueError):
        TemporalWindowConfig(window_seconds=0)


def test_stride_must_be_positive():
    with pytest.raises(ValueError):
        TemporalWindowConfig(stride_seconds=0)


def test_stride_cannot_exceed_window():
    with pytest.raises(ValueError):
        TemporalWindowConfig(
            window_seconds=10.0,
            stride_seconds=20.0,
        )


def test_build_window_contains_events_in_interval():
    start = datetime(2026, 10, 4, 10, 0, 0, tzinfo=timezone.utc)

    events = [
        make_event(
            "flow-001",
            start + timedelta(seconds=1),
        ),
        make_event(
            "flow-002",
            start + timedelta(seconds=5),
        ),
        make_event(
            "flow-003",
            start + timedelta(seconds=9),
        ),
    ]

    engine = RollingWindowEngine()

    window = engine.build_window(start, events)

    assert len(window.events) == 3
    assert window.start == start
    assert window.end == start + timedelta(seconds=10)


def test_event_at_end_boundary_is_excluded():
    start = datetime(2026, 10, 4, 10, 0, 0, tzinfo=timezone.utc)

    events = [
        make_event(
            "flow-001",
            start + timedelta(seconds=10),
        ),
    ]

    engine = RollingWindowEngine()

    window = engine.build_window(start, events)

    assert len(window.events) == 0


def test_event_before_window_is_excluded():
    start = datetime(2026, 10, 4, 10, 0, 0, tzinfo=timezone.utc)

    events = [
        make_event(
            "flow-001",
            start - timedelta(seconds=1),
        ),
    ]

    engine = RollingWindowEngine()

    window = engine.build_window(start, events)

    assert len(window.events) == 0


def test_next_window_advances_by_stride():
    start = datetime(2026, 10, 4, 10, 0, 0, tzinfo=timezone.utc)

    engine = RollingWindowEngine()

    next_start = engine.next_start(start)

    assert next_start == start + timedelta(seconds=1)


def test_overlapping_windows_share_events():
    start = datetime(2026, 10, 4, 10, 0, 0, tzinfo=timezone.utc)

    event = make_event(
        "flow-001",
        start + timedelta(seconds=5),
    )

    events = [event]

    engine = RollingWindowEngine()

    first_window = engine.build_window(start, events)
    second_window = engine.build_window(
        engine.next_start(start),
        events,
    )

    assert event in first_window.events
    assert event in second_window.events