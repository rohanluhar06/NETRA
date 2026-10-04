from datetime import datetime, timedelta, timezone

import pytest

from temporal import BehavioralMemory, BehavioralMemoryConfig, BehavioralMemoryRecord


def test_default_memory_configuration():
    config = BehavioralMemoryConfig()

    assert config.ttl_seconds == 600.0
    assert config.max_entries == 100_000


def test_custom_memory_configuration():
    config = BehavioralMemoryConfig(
        ttl_seconds=300.0,
        max_entries=1_000,
    )

    assert config.ttl_seconds == 300.0
    assert config.max_entries == 1_000
    assert config.ttl == timedelta(seconds=300)


def test_ttl_must_be_positive():
    with pytest.raises(ValueError):
        BehavioralMemoryConfig(ttl_seconds=0)


def test_max_entries_must_be_positive():
    with pytest.raises(ValueError):
        BehavioralMemoryConfig(max_entries=0)


def test_behavioral_memory_record():
    timestamp = datetime(
        2026,
        10,
        4,
        10,
        0,
        0,
        tzinfo=timezone.utc,
    )

    record = BehavioralMemoryRecord(
        source="10.0.0.5",
        destination="203.0.113.10",
        first_seen=timestamp,
        last_seen=timestamp,
    )

    assert record.source == "10.0.0.5"
    assert record.destination == "203.0.113.10"
    assert record.first_seen == timestamp
    assert record.last_seen == timestamp
    assert record.observation_count == 1


def test_memory_stores_new_relationship():
    memory = BehavioralMemory()

    timestamp = datetime(
        2026,
        10,
        4,
        10,
        0,
        0,
        tzinfo=timezone.utc,
    )

    memory.observe(
        "10.0.0.5",
        "203.0.113.10",
        timestamp,
    )

    record = memory.get(
        "10.0.0.5",
        "203.0.113.10",
    )

    assert record is not None
    assert record.observation_count == 1
    assert record.first_seen == timestamp
    assert record.last_seen == timestamp


def test_memory_updates_existing_relationship():
    memory = BehavioralMemory()

    first_timestamp = datetime(
        2026,
        10,
        4,
        10,
        0,
        0,
        tzinfo=timezone.utc,
    )

    second_timestamp = first_timestamp + timedelta(seconds=60)

    memory.observe(
        "10.0.0.5",
        "203.0.113.10",
        first_timestamp,
    )

    memory.observe(
        "10.0.0.5",
        "203.0.113.10",
        second_timestamp,
    )

    record = memory.get(
        "10.0.0.5",
        "203.0.113.10",
    )

    assert record is not None
    assert record.observation_count == 2
    assert record.first_seen == first_timestamp
    assert record.last_seen == second_timestamp


def test_memory_expires_old_relationship():
    config = BehavioralMemoryConfig(ttl_seconds=60)

    memory = BehavioralMemory(config)

    first_timestamp = datetime(
        2026,
        10,
        4,
        10,
        0,
        0,
        tzinfo=timezone.utc,
    )

    later_timestamp = first_timestamp + timedelta(seconds=61)

    memory.observe(
        "10.0.0.5",
        "203.0.113.10",
        first_timestamp,
    )

    memory.expire(later_timestamp)

    assert memory.get(
        "10.0.0.5",
        "203.0.113.10",
    ) is None


def test_memory_retains_relationship_within_ttl():
    config = BehavioralMemoryConfig(ttl_seconds=60)

    memory = BehavioralMemory(config)

    first_timestamp = datetime(
        2026,
        10,
        4,
        10,
        0,
        0,
        tzinfo=timezone.utc,
    )

    later_timestamp = first_timestamp + timedelta(seconds=59)

    memory.observe(
        "10.0.0.5",
        "203.0.113.10",
        first_timestamp,
    )

    memory.expire(later_timestamp)

    assert memory.get(
        "10.0.0.5",
        "203.0.113.10",
    ) is not None


def test_memory_enforces_max_entries():
    config = BehavioralMemoryConfig(
        ttl_seconds=600,
        max_entries=2,
    )

    memory = BehavioralMemory(config)

    timestamp = datetime(
        2026,
        10,
        4,
        10,
        0,
        0,
        tzinfo=timezone.utc,
    )

    memory.observe("10.0.0.1", "203.0.113.1", timestamp)
    memory.observe(
        "10.0.0.2",
        "203.0.113.2",
        timestamp + timedelta(seconds=1),
    )
    memory.observe(
        "10.0.0.3",
        "203.0.113.3",
        timestamp + timedelta(seconds=2),
    )

    assert memory.size() == 2

    assert memory.get(
        "10.0.0.1",
        "203.0.113.1",
    ) is None