from unittest.mock import MagicMock, patch

import pytest

from app import (
    ADMIN_USERNAME,
    HISTORY_PATH,
    analyze_entry,
    build_vibe_chart,
    check_credentials,
    filter_entries_by_date_range,
    load_history,
    normalize_analysis,
    parse_entry_date,
    resolve_commentary_type,
    save_history,
    score_color,
)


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


def test_resolve_commentary_type_roast():
    assert resolve_commentary_type("roast") == "roast"


def test_resolve_commentary_type_toast():
    assert resolve_commentary_type("toast") == "toast"


def test_resolve_commentary_type_surprise(monkeypatch):
    monkeypatch.setattr("app.random.random", lambda: 0.1)
    assert resolve_commentary_type("surprise") == "roast"
    monkeypatch.setattr("app.random.random", lambda: 0.9)
    assert resolve_commentary_type("surprise") == "toast"


def test_normalize_analysis_clamps_score():
    result = normalize_analysis({"vibe_score": 150, "emotions": ["a"], "commentary": "x"})
    assert result["vibe_score"] == 100


def test_normalize_analysis_pads_emotions():
    result = normalize_analysis({"vibe_score": 50, "emotions": ["a"], "commentary": "x"})
    assert len(result["emotions"]) == 3


def test_normalize_analysis_fallback_commentary():
    result = normalize_analysis({"vibe_score": 50, "emotions": ["a", "b", "c"], "commentary": ""})
    assert result["commentary"] != ""


@patch("app.genai.Client")
def test_analyze_entry_returns_normalized_result(mock_client_cls):
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_client.models.generate_content.return_value = MagicMock(
        text='{"vibe_score": 72, "emotions": ["tired", "hopeful", "wired"], "commentary": "Bold energy."}'
    )

    result = analyze_entry("Long day at work.", "toast", api_key="fake-key")

    assert result["vibe_score"] == 72
    assert result["emotions"] == ["tired", "hopeful", "wired"]
    assert result["commentary"] == "Bold energy."
    mock_client.models.generate_content.assert_called_once()


def test_build_vibe_chart_empty_shows_message():
    fig = build_vibe_chart([])
    assert fig.layout.annotations[0].text == "Submit your first entry to start tracking your vibe"


def test_build_vibe_chart_with_entries():
    entries = [
        {"timestamp": "2026-06-01T10:00:00.000Z", "vibe_score": 40, "emotions": ["tired", "sad", "calm"]},
        {"timestamp": "2026-06-02T10:00:00.000Z", "vibe_score": 80, "emotions": ["happy", "excited", "grateful"]},
    ]
    fig = build_vibe_chart(entries)
    assert len(fig.data[0].x) == 2
    assert list(fig.data[0].y) == [40, 80]


def test_parse_entry_date():
    assert parse_entry_date("2026-06-14T16:30:00.000Z").isoformat() == "2026-06-14"


def test_filter_entries_by_date_range():
    entries = [
        {"timestamp": "2026-06-01T10:00:00.000Z", "vibe_score": 40, "emotions": ["a", "b", "c"]},
        {"timestamp": "2026-06-02T10:00:00.000Z", "vibe_score": 80, "emotions": ["a", "b", "c"]},
        {"timestamp": "2026-06-03T10:00:00.000Z", "vibe_score": 60, "emotions": ["a", "b", "c"]},
    ]
    filtered = filter_entries_by_date_range(
        entries,
        parse_entry_date("2026-06-02T00:00:00.000Z"),
        parse_entry_date("2026-06-02T23:59:59.000Z"),
    )
    assert len(filtered) == 1
    assert filtered[0]["vibe_score"] == 80


def test_filter_entries_by_date_range_swaps_inverted_bounds():
    entries = [
        {"timestamp": "2026-06-01T10:00:00.000Z", "vibe_score": 40, "emotions": ["a", "b", "c"]},
    ]
    filtered = filter_entries_by_date_range(
        entries,
        parse_entry_date("2026-06-05T00:00:00.000Z"),
        parse_entry_date("2026-06-01T00:00:00.000Z"),
    )
    assert len(filtered) == 1


def test_build_vibe_chart_custom_empty_message():
    fig = build_vibe_chart([], empty_message="No entries in this date range")
    assert fig.layout.annotations[0].text == "No entries in this date range"


def test_check_credentials_valid(monkeypatch):
    monkeypatch.setattr("app.get_admin_password", lambda: "secret")
    assert check_credentials(ADMIN_USERNAME, "secret") is True


def test_check_credentials_invalid_password(monkeypatch):
    monkeypatch.setattr("app.get_admin_password", lambda: "secret")
    assert check_credentials(ADMIN_USERNAME, "wrong") is False


def test_check_credentials_missing_env_password(monkeypatch):
    monkeypatch.setattr("app.get_admin_password", lambda: "")
    assert check_credentials(ADMIN_USERNAME, "secret") is False


def test_score_color_low():
    assert score_color(30) == "#ef4444"


def test_score_color_mid():
    assert score_color(55) == "#eab308"


def test_score_color_high():
    assert score_color(85) == "#22c55e"
