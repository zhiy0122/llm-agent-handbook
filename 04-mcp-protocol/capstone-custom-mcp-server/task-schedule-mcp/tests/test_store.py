from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from store import Priority, Store


@pytest.fixture()
def store(tmp_path: Path) -> Store:
    return Store(tmp_path / "data")


def test_add_and_list_task(store: Store) -> None:
    task = store.add_task("交房租", due="2026-12-05", priority=Priority.high)
    assert task.title == "交房租"
    assert task.due is not None

    rows = store.list_tasks()
    assert [item.id for item in rows] == [task.id]


def test_complete_task(store: Store) -> None:
    task = store.add_task("预约体检")
    done = store.complete_task(task.id)
    assert done.done is True
    assert store.list_tasks() == []
    assert len(store.list_tasks(include_done=True)) == 1


def test_complete_missing_task_has_hint(store: Store) -> None:
    with pytest.raises(ValueError) as exc:
        store.complete_task("nope")
    assert "list_tasks" in str(exc.value)


def test_invalid_time_rejected(store: Store) -> None:
    with pytest.raises(ValueError):
        store.add_event("评审", "2026-12-03", "10:00", "09:00")


def test_non_zero_padded_time_compares_correctly(store: Store) -> None:
    event = store.add_event("站会", "2026-12-03", "9:00", "10:00")
    assert event.start == "9:00"
    with pytest.raises(ValueError):
        store.add_event("倒序", "2026-12-03", "10:00", "9:30")


def test_events_filter_and_sort(store: Store) -> None:
    store.add_event("站会", "2026-12-03", "09:30", "09:45")
    store.add_event("评审", "2026-12-03", "14:00", "15:00")
    store.add_event("体检", "2026-12-04", "08:00", "10:00")

    rows = store.list_events(on_date="2026-12-03")
    assert [item.title for item in rows] == ["站会", "评审"]


def test_search_matches_task_and_event(store: Store) -> None:
    store.add_task("交房租")
    store.add_event("房租相关会议", "2026-12-03", "10:00", "11:00", notes="和房东确认")
    result = store.search("房租")
    assert len(result["tasks"]) == 1
    assert len(result["events"]) == 1


def test_persistence_across_instances(tmp_path: Path) -> None:
    first = Store(tmp_path / "data")
    task = first.add_task("写周报")
    second = Store(tmp_path / "data")
    assert [item.id for item in second.list_tasks()] == [task.id]


def test_empty_query_rejected(store: Store) -> None:
    with pytest.raises(ValueError):
        store.search("  ")
