"""Markdown-file-based storage for devlog entries."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path

LOG_DIR = Path.home() / ".local" / "share" / "devlog"
ENTRIES_FILE = LOG_DIR / "entries.jsonl"


def _ensure_dir() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def add_entry(text: str, tags: list[str], ts: datetime | None = None) -> dict:
    _ensure_dir()
    entry = {
        "id": int((ts or datetime.now()).timestamp() * 1000),
        "ts": (ts or datetime.now()).isoformat(),
        "date": (ts or datetime.now()).date().isoformat(),
        "text": text.strip(),
        "tags": tags,
    }
    with ENTRIES_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def _load_all() -> list[dict]:
    if not ENTRIES_FILE.exists():
        return []
    entries = []
    with ENTRIES_FILE.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return entries


def get_entries_for_date(d: date) -> list[dict]:
    return [e for e in _load_all() if e.get("date") == d.isoformat()]


def get_entries_for_week(week_start: date) -> list[dict]:
    week_end = week_start + timedelta(days=6)
    return [
        e for e in _load_all()
        if week_start.isoformat() <= e.get("date", "") <= week_end.isoformat()
    ]


def get_recent_entries(days: int = 7) -> list[dict]:
    cutoff = (date.today() - timedelta(days=days)).isoformat()
    return [e for e in _load_all() if e.get("date", "") >= cutoff]


def get_all_entries() -> list[dict]:
    return _load_all()


def current_week_start() -> date:
    today = date.today()
    return today - timedelta(days=today.weekday())
