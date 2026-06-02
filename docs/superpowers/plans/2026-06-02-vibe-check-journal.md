# Vibe Check Journal Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a single-file Streamlit app that analyzes journal entries with Gemini, saves results to `history.json`, and charts vibe scores over time.

**Architecture:** Pure monolith in `app.py` — config constants, testable helper functions, and Streamlit UI in one file. Session state mirrors disk history; atomic JSON writes on submit. Unit tests cover helpers only (no Streamlit e2e).

**Tech Stack:** Python 3.11+, Streamlit, google-generativeai, Plotly, python-dotenv, pytest

**Spec reference:** `docs/superpowers/specs/2026-06-02-vibe-check-journal-design.md`

---

## File Map

| File | Responsibility |
|---|---|
| `app.py` | Entire app: config, helpers, CSS, UI |
| `history.json` | Runtime data (gitignored, auto-created) |
| `.env` / `.env.example` | API key config |
| `requirements.txt` | Python dependencies |
| `.gitignore` | Ignore secrets, venv, history |
| `tests/test_helpers.py` | Unit tests for pure functions in `app.py` |

---

### Task 1: Project Scaffolding

**Files:**
- Create: `.gitignore`
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `tests/test_helpers.py` (empty placeholder)
- Modify: `app.py` (replace empty file with stub)

- [ ] **Step 1: Create `.gitignore`**

```gitignore
.env
history.json
venv/
__pycache__/
*.pyc
.pytest_cache/
.streamlit/secrets.toml
```

- [ ] **Step 2: Create `requirements.txt`**

```
streamlit>=1.32.0
google-generativeai>=0.8.0
plotly>=5.18.0
python-dotenv>=1.0.0
pytest>=8.0.0
```

- [ ] **Step 3: Create `.env.example`**

```
GEMINI_API_KEY=your_api_key_here
```

- [ ] **Step 4: Create minimal `app.py` stub**

```python
"""Vibe Check Journal — single-file Streamlit app."""
```

- [ ] **Step 5: Create empty test file**

```python
# tests/test_helpers.py
```

- [ ] **Step 6: Install dependencies**

Run: `pip install -r requirements.txt`
Expected: All packages install without error

- [ ] **Step 7: Commit**

```bash
git add .gitignore requirements.txt .env.example app.py tests/test_helpers.py
git commit -m "chore: add project scaffolding for Vibe Check Journal"
```

---

### Task 2: History Persistence Helpers

**Files:**
- Modify: `app.py` (add constants + load/save functions)
- Modify: `tests/test_helpers.py`

- [ ] **Step 1: Write failing tests for history helpers**

Add to `tests/test_helpers.py`:

```python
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
```

Note: the test references `load_history_with_warning` — implement both `load_history()` (returns list) and `load_history_with_warning()` (returns tuple) OR adjust tests to match. Use this design:

- `load_history_with_warning() -> tuple[list, str | None]`
- `load_history() -> list` calls the above and returns just entries

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_helpers.py -v`
Expected: FAIL — `ImportError: cannot import name 'load_history'`

- [ ] **Step 3: Add persistence helpers to `app.py`**

Add below the docstring in `app.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_helpers.py -v`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_helpers.py
git commit -m "feat: add history.json load/save helpers with atomic writes"
```

---

### Task 3: Mode Resolution & Response Validation

**Files:**
- Modify: `app.py`
- Modify: `tests/test_helpers.py`

- [ ] **Step 1: Write failing tests**

Append to `tests/test_helpers.py`:

```python
from app import normalize_analysis, resolve_commentary_type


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_helpers.py -v`
Expected: FAIL — import errors for new functions

- [ ] **Step 3: Implement in `app.py`**

Add imports and functions:

```python
import random

MAX_PROMPT_CHARS = 4000


def resolve_commentary_type(mode_selected: str) -> str:
    if mode_selected == "surprise":
        return "roast" if random.random() < 0.5 else "toast"
    return mode_selected


def normalize_analysis(raw: dict) -> dict:
    score = int(raw.get("vibe_score", 50))
    score = max(1, min(100, score))

    emotions = [str(e).strip() for e in raw.get("emotions", []) if str(e).strip()]
    while len(emotions) < 3:
        emotions.append("reflective")
    emotions = emotions[:3]

    commentary = str(raw.get("commentary", "")).strip()
    if not commentary:
        commentary = "Your vibe is truly indescribable — and not in a good way."

    return {
        "vibe_score": score,
        "emotions": emotions,
        "commentary": commentary,
    }


def truncate_entry(text: str) -> str:
    text = text.strip()
    if len(text) <= MAX_PROMPT_CHARS:
        return text
    return text[:MAX_PROMPT_CHARS]
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_helpers.py -v`
Expected: 9 passed

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_helpers.py
git commit -m "feat: add mode resolution and analysis normalization helpers"
```

---

### Task 4: Gemini Analysis Function

**Files:**
- Modify: `app.py`
- Modify: `tests/test_helpers.py`

- [ ] **Step 1: Write failing test with mocked Gemini**

Append to `tests/test_helpers.py`:

```python
from unittest.mock import MagicMock, patch

from app import analyze_entry


@patch("app.genai.GenerativeModel")
def test_analyze_entry_returns_normalized_result(mock_model_cls):
    mock_model = MagicMock()
    mock_model_cls.return_value = mock_model
    mock_model.generate_content.return_value = MagicMock(
        text='{"vibe_score": 72, "emotions": ["tired", "hopeful", "wired"], "commentary": "Bold energy."}'
    )

    result = analyze_entry("Long day at work.", "toast", api_key="fake-key")

    assert result["vibe_score"] == 72
    assert result["emotions"] == ["tired", "hopeful", "wired"]
    assert result["commentary"] == "Bold energy."
    mock_model.generate_content.assert_called_once()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_helpers.py::test_analyze_entry_returns_normalized_result -v`
Expected: FAIL — `ImportError: cannot import name 'analyze_entry'`

- [ ] **Step 3: Implement `analyze_entry` in `app.py`**

Add imports at top:

```python
import google.generativeai as genai

MODEL_NAME = "gemini-2.0-flash"
```

Add functions:

```python
def build_prompt(entry_text: str, commentary_type: str) -> str:
    tone = (
        "Write a sarcastic, witty roast. Be playful about the situation — never cruel or personal."
        if commentary_type == "roast"
        else "Write a warm, motivational toast that references specific details from the entry."
    )
    return f"""Analyze this journal entry and respond with JSON only.

Entry:
{entry_text}

Commentary style: {commentary_type}
{tone}

Return JSON with exactly these keys:
- vibe_score: integer 1-100 reflecting overall emotional vibe
- emotions: array of exactly 3 emotion words
- commentary: one or two sentences in the requested style
"""


def analyze_entry(entry_text: str, commentary_type: str, api_key: str) -> dict:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        MODEL_NAME,
        generation_config={
            "response_mime_type": "application/json",
        },
    )
    prompt = build_prompt(truncate_entry(entry_text), commentary_type)

    last_error = None
    for _ in range(2):
        try:
            response = model.generate_content(prompt)
            raw = json.loads(response.text)
            return normalize_analysis(raw)
        except (json.JSONDecodeError, ValueError, AttributeError) as exc:
            last_error = exc
            continue
        except Exception as exc:
            raise RuntimeError(f"Gemini API error: {exc}") from exc

    raise RuntimeError(f"Failed to parse Gemini response: {last_error}")
```

- [ ] **Step 4: Run all tests**

Run: `pytest tests/test_helpers.py -v`
Expected: 10 passed

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_helpers.py
git commit -m "feat: add Gemini analyze_entry with JSON response and retry"
```

---

### Task 5: Plotly Chart Builder

**Files:**
- Modify: `app.py`
- Modify: `tests/test_helpers.py`

- [ ] **Step 1: Write failing test**

Append to `tests/test_helpers.py`:

```python
from app import build_vibe_chart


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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_helpers.py::test_build_vibe_chart_empty_shows_message -v`
Expected: FAIL

- [ ] **Step 3: Implement `build_vibe_chart` in `app.py`**

Add import:

```python
import plotly.graph_objects as go
```

Add function:

```python
def build_vibe_chart(entries: list):
    if not entries:
        fig = go.Figure()
        fig.update_layout(
            xaxis={"visible": False},
            yaxis={"visible": False},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=400,
            annotations=[
                {
                    "text": "Submit your first entry to start tracking your vibe",
                    "xref": "paper",
                    "yref": "paper",
                    "x": 0.5,
                    "y": 0.5,
                    "showarrow": False,
                    "font": {"size": 16, "color": "#888"},
                }
            ],
        )
        return fig

    sorted_entries = sorted(entries, key=lambda e: e["timestamp"])
    x = [e["timestamp"] for e in sorted_entries]
    y = [e["vibe_score"] for e in sorted_entries]
    hover = [
        f"Score: {e['vibe_score']}<br>Top emotion: {e['emotions'][0]}"
        for e in sorted_entries
    ]

    fig = go.Figure(
        data=[
            go.Scatter(
                x=x,
                y=y,
                mode="lines+markers",
                line={"color": "#a855f7", "width": 3},
                marker={"size": 8, "color": "#ec4899"},
                hovertext=hover,
                hoverinfo="text",
            )
        ]
    )
    fig.add_hline(y=50, line_dash="dash", line_color="#555", opacity=0.6)
    fig.update_layout(
        yaxis={"range": [0, 100], "title": "Vibe Score"},
        xaxis={"title": "Date"},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=400,
        margin={"l": 40, "r": 20, "t": 30, "b": 40},
        font={"color": "#e5e5e5"},
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#333")
    return fig
```

- [ ] **Step 4: Run all tests**

Run: `pytest tests/test_helpers.py -v`
Expected: 12 passed

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_helpers.py
git commit -m "feat: add Plotly vibe score chart builder"
```

---

### Task 6: Custom CSS & Score Color Helper

**Files:**
- Modify: `app.py`
- Modify: `tests/test_helpers.py`

- [ ] **Step 1: Write failing test for score color**

Append to `tests/test_helpers.py`:

```python
from app import score_color


def test_score_color_low():
    assert score_color(30) == "#ef4444"


def test_score_color_mid():
    assert score_color(55) == "#eab308"


def test_score_color_high():
    assert score_color(85) == "#22c55e"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_helpers.py::test_score_color_low -v`
Expected: FAIL

- [ ] **Step 3: Add CSS and helper to `app.py`**

```python
CUSTOM_CSS = """
<style>
    .stApp { background-color: #0f0f0f; color: #e5e5e5; }
    .vibe-card {
        background: #1a1a2e;
        border-radius: 12px;
        padding: 1.25rem;
        margin-top: 1rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    }
    .vibe-score {
        font-size: 3rem;
        font-weight: 700;
        line-height: 1;
    }
    .emotion-pill {
        display: inline-block;
        background: linear-gradient(135deg, #7c3aed, #ec4899);
        color: white;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        font-size: 0.85rem;
        margin-right: 0.5rem;
        margin-bottom: 0.5rem;
    }
    .commentary-box {
        border-left: 4px solid #a855f7;
        padding-left: 1rem;
        margin-top: 1rem;
        font-style: italic;
        color: #d4d4d4;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
"""


def score_color(vibe_score: int) -> str:
    if vibe_score < 40:
        return "#ef4444"
    if vibe_score <= 70:
        return "#eab308"
    return "#22c55e"
```

- [ ] **Step 4: Run all tests**

Run: `pytest tests/test_helpers.py -v`
Expected: 15 passed

- [ ] **Step 5: Commit**

```bash
git add app.py tests/test_helpers.py
git commit -m "feat: add dark theme CSS and score color helper"
```

---

### Task 7: Streamlit UI & Session State

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Add imports and env loading to `app.py`**

```python
from datetime import datetime, timezone

import streamlit as st
from dotenv import load_dotenv

load_dotenv()
```

- [ ] **Step 2: Add `init_session_state` and `render_history` helpers**

```python
def init_session_state() -> None:
    if "entries" not in st.session_state:
        entries, warning = load_history_with_warning()
        st.session_state.entries = entries
        st.session_state.history_warning = warning
    if "last_result" not in st.session_state:
        st.session_state.last_result = None


def render_history(entries: list) -> None:
    if not entries:
        return
    st.subheader("Journal History")
    for entry in entries:
        ts = entry["timestamp"].replace("T", " ")[:19]
        emotions = ", ".join(entry["emotions"])
        label = f"{ts} · Score: {entry['vibe_score']} · {emotions}"
        with st.expander(label):
            st.markdown(f"**Mode:** {entry['mode_selected']} → {entry['commentary_type']}")
            st.markdown(f"**Entry:**\n\n{entry['entry_text']}")
            icon = "🔥" if entry["commentary_type"] == "roast" else "🥂"
            st.markdown(f"{icon} {entry['commentary']}")


def render_result_card(result: dict) -> None:
    color = score_color(result["vibe_score"])
    icon = "🔥" if result["commentary_type"] == "roast" else "🥂"
    pills = "".join(f'<span class="emotion-pill">{e}</span>' for e in result["emotions"])
    st.markdown(
        f"""
        <div class="vibe-card">
            <div class="vibe-score" style="color:{color}">{result['vibe_score']}</div>
            <div style="margin-top:0.5rem">{pills}</div>
            <div class="commentary-box">{icon} {result['commentary']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
```

- [ ] **Step 3: Add `main()` with full layout**

```python
def main() -> None:
    st.set_page_config(page_title="Vibe Check Journal", layout="wide", page_icon="📓")
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    init_session_state()

    if st.session_state.history_warning:
        st.warning(st.session_state.history_warning)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        st.error("Missing GEMINI_API_KEY. Add it to your .env file.")

    st.title("Vibe Check Journal")
    st.caption("Write it out. Get your vibe score. Take the roast or toast.")

    col_write, col_chart = st.columns([3, 2])

    with col_write:
        mode_label = st.radio(
            "Commentary mode",
            options=["roast", "toast", "surprise"],
            format_func=lambda x: {"roast": "Roast", "toast": "Toast", "surprise": "Surprise me"}[x],
            horizontal=True,
        )
        entry_text = st.text_area(
            "Today's entry",
            placeholder="What's on your mind today?",
            height=200,
        )
        submit_disabled = not api_key
        if st.button("Check My Vibe", type="primary", disabled=submit_disabled):
            if not entry_text.strip():
                st.warning("Write something first — blank pages get a vibe score of existential dread.")
            else:
                commentary_type = resolve_commentary_type(mode_label)
                with st.spinner("Analyzing your vibe..."):
                    try:
                        analysis = analyze_entry(entry_text, commentary_type, api_key)
                        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
                        entry = {
                            "id": timestamp,
                            "timestamp": timestamp,
                            "entry_text": entry_text.strip(),
                            "vibe_score": analysis["vibe_score"],
                            "emotions": analysis["emotions"],
                            "commentary_type": commentary_type,
                            "commentary": analysis["commentary"],
                            "mode_selected": mode_label,
                        }
                        st.session_state.entries.insert(0, entry)
                        save_history(st.session_state.entries)
                        st.session_state.last_result = entry
                    except RuntimeError as exc:
                        st.error(str(exc))

        if st.session_state.last_result:
            render_result_card(st.session_state.last_result)

    with col_chart:
        st.subheader("Vibe Trends")
        st.plotly_chart(build_vibe_chart(st.session_state.entries), use_container_width=True, config={"displayModeBar": False})

    render_history(st.session_state.entries)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Verify app starts**

Run: `streamlit run app.py --server.headless true`
Expected: App starts without import/syntax errors (Ctrl+C to stop). With no API key, error banner shows and button is disabled.

- [ ] **Step 5: Commit**

```bash
git add app.py
git commit -m "feat: wire up Streamlit UI with journal input, chart, and history"
```

---

### Task 8: Manual Smoke Test

**Files:** None (verification only)

- [ ] **Step 1: Create local `.env` with real API key**

```bash
cp .env.example .env
# Edit .env and set GEMINI_API_KEY
```

- [ ] **Step 2: Run the app**

Run: `streamlit run app.py`

- [ ] **Step 3: Execute manual checklist from spec**

- [ ] Submit with **Roast** mode — score, 3 emotions, roast appear; entry in history
- [ ] Submit with **Toast** mode — toast commentary appears
- [ ] Submit with **Surprise me** — verify `commentary_type` is roast or toast (check expander)
- [ ] Restart app — previous entries and chart persist from `history.json`
- [ ] Submit multiple entries — chart shows multiple points in chronological order
- [ ] History expanders show full entry text, commentary, mode, timestamp
- [ ] Remove API key from `.env`, restart — error banner, submit disabled
- [ ] Submit empty text — warning shown, no API call
- [ ] Narrow browser window — columns stack vertically

- [ ] **Step 4: Run unit tests one final time**

Run: `pytest tests/test_helpers.py -v`
Expected: 15 passed

- [ ] **Step 5: Commit any fixes from smoke test**

```bash
git add -A
git commit -m "fix: address issues found during manual smoke test"
```

(Skip this commit if smoke test found no issues.)

---

## Spec Coverage Check

| Spec requirement | Task |
|---|---|
| Single-file `app.py` | Tasks 2–7 |
| Mode picker Roast/Toast/Surprise | Task 7 |
| Surprise = 50/50 coin flip | Task 3 |
| Unlimited timestamped entries | Task 7 |
| `GEMINI_API_KEY` via `.env` | Tasks 1, 7 |
| Full history expanders | Task 7 |
| Two-column responsive layout | Task 7 |
| Gemini JSON structured output | Task 4 |
| Score 1–100, 3 emotions, commentary | Tasks 3–4 |
| `history.json` atomic persistence | Task 2 |
| Plotly line chart | Task 5 |
| Dark modern CSS | Task 6 |
| Edge cases (empty, missing key, corrupt JSON) | Tasks 2, 7, 8 |

## Self-Review Notes

- All tasks include concrete code — no TBD placeholders
- Helper functions are unit-tested; Streamlit UI verified manually (appropriate for v1 scope)
- Function names consistent across tasks: `load_history`, `save_history`, `resolve_commentary_type`, `normalize_analysis`, `analyze_entry`, `build_vibe_chart`, `score_color`
- Single-file constraint preserved — tests import from `app.py` directly
