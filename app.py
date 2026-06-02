"""Vibe Check Journal — single-file Streamlit app."""

import json
import os
from pathlib import Path

HISTORY_PATH = Path("history.json")


def load_history_with_warning() -> tuple[list, str | None]:
    if not HISTORY_PATH.exists():
        return [], None
    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
        return data.get("entries", []), None
    except (json.JSONDecodeError, OSError):
        return [], "history.json was corrupt — starting fresh."


def load_history() -> list:
    entries, _ = load_history_with_warning()
    return entries


def save_history(entries: list) -> None:
    tmp_path = HISTORY_PATH.with_suffix(".json.tmp")
    payload = json.dumps({"entries": entries}, indent=2)
    tmp_path.write_text(payload, encoding="utf-8")
    os.replace(tmp_path, HISTORY_PATH)
