"""Append-only history log (history.jsonl)."""

import json
from pathlib import Path
from .models import HistoryEvent, _now


def append_event(aidlc_path: Path, event_type: str, phase: str | None = None, details: dict | None = None):
    event = HistoryEvent(timestamp=_now(), event_type=event_type, phase=phase, details=details or {})
    log_file = aidlc_path / "history.jsonl"
    with open(log_file, "a") as f:
        f.write(json.dumps(event.to_dict()) + "\n")


def read_history(aidlc_path: Path) -> list[dict]:
    log_file = aidlc_path / "history.jsonl"
    if not log_file.exists():
        return []
    events = []
    for line in log_file.read_text().splitlines():
        if line.strip():
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return events
