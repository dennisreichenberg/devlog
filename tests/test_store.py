"""Unit tests for devlog store logic (streak, date filtering)."""

import json
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest

import devlog.store as store_mod


@pytest.fixture(autouse=True)
def tmp_store(tmp_path):
    """Redirect store to a temp directory for every test."""
    tmp_log_dir = tmp_path / "devlog"
    tmp_entries = tmp_log_dir / "entries.jsonl"
    with (
        patch.object(store_mod, "LOG_DIR", tmp_log_dir),
        patch.object(store_mod, "ENTRIES_FILE", tmp_entries),
    ):
        yield


def test_add_and_retrieve_today():
    today = datetime.now()
    store_mod.add_entry("finished the auth module", ["auth"], ts=today)
    entries = store_mod.get_entries_for_date(today.date())
    assert len(entries) == 1
    assert entries[0]["text"] == "finished the auth module"
    assert entries[0]["tags"] == ["auth"]


def test_get_entries_for_week():
    week_start = store_mod.current_week_start()
    mid_week = datetime.combine(week_start + timedelta(days=2), datetime.min.time())
    next_week = datetime.combine(week_start + timedelta(days=8), datetime.min.time())

    store_mod.add_entry("in-week entry", [], ts=mid_week)
    store_mod.add_entry("next-week entry", [], ts=next_week)

    entries = store_mod.get_entries_for_week(week_start)
    texts = [e["text"] for e in entries]
    assert "in-week entry" in texts
    assert "next-week entry" not in texts


def test_get_recent_entries():
    now = datetime.now()
    old = datetime.combine(date.today() - timedelta(days=10), datetime.min.time())

    store_mod.add_entry("recent", [], ts=now)
    store_mod.add_entry("old", [], ts=old)

    recent = store_mod.get_recent_entries(days=7)
    texts = [e["text"] for e in recent]
    assert "recent" in texts
    assert "old" not in texts


def test_streak_zero_if_no_entries():
    from devlog.cli import _compute_streak
    assert _compute_streak([]) == 0


def test_streak_consecutive_days():
    from devlog.cli import _compute_streak
    today = date.today()
    days = [(today - timedelta(days=i)).isoformat() for i in range(5)]
    assert _compute_streak(days) == 5


def test_streak_broken():
    from devlog.cli import _compute_streak
    today = date.today()
    days = [today.isoformat(), (today - timedelta(days=2)).isoformat()]
    assert _compute_streak(days) == 1
