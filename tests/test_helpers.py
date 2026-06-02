import json
from pathlib import Path

import pytest

from app import load_history, save_history, HISTORY_PATH


@pytest.fixture
def history_file(tmp_path, monkeypatch):
    path = tmp_path / "history.json"
    monkeypatch.setattr("app.HISTORY_PATH", path)
    return path


def test_load_history_missing_file_returns_empty(history_file):
    assert load_history() == []


def test_load_history_corrupt_file_returns_empty(history_file, monkeypatch):
    history_file.write_text("not json", encoding="utf-8")
    from app import load_history_with_warning
    entries, warning = load_history_with_warning()
    assert entries == []
    assert warning is not None


def test_save_and_load_roundtrip(history_file):
    entries = [
        {
            "id": "2026-06-02T12:00:00.000Z",
            "timestamp": "2026-06-02T12:00:00.000Z",
            "entry_text": "Hello",
            "vibe_score": 80,
            "emotions": ["happy", "calm", "grateful"],
            "commentary_type": "toast",
            "commentary": "Nice vibe.",
            "mode_selected": "toast",
        }
    ]
    save_history(entries)
    assert load_history() == entries
