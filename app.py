"""Vibe Check Journal — single-file Streamlit app."""

import json
import os
import random
from datetime import date, datetime, timezone
from pathlib import Path

from google import genai
from google.genai import types
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

HISTORY_PATH = Path("history.json")
MAX_PROMPT_CHARS = 4000
MODEL_NAME = "gemini-2.5-flash"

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
    client = genai.Client(api_key=api_key)
    prompt = build_prompt(truncate_entry(entry_text), commentary_type)

    last_error = None
    for _ in range(2):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                ),
            )
            raw = json.loads(response.text)
            return normalize_analysis(raw)
        except (json.JSONDecodeError, ValueError, AttributeError) as exc:
            last_error = exc
            continue
        except Exception as exc:
            raise RuntimeError(f"Gemini API error: {exc}") from exc

    raise RuntimeError(f"Failed to parse Gemini response: {last_error}")


def parse_entry_date(timestamp: str) -> date:
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00")).date()


def get_entry_date_bounds(entries: list) -> tuple[date, date]:
    dates = [parse_entry_date(e["timestamp"]) for e in entries]
    return min(dates), max(dates)


def filter_entries_by_date_range(entries: list, start_date: date, end_date: date) -> list:
    if start_date > end_date:
        start_date, end_date = end_date, start_date
    return [
        e
        for e in entries
        if start_date <= parse_entry_date(e["timestamp"]) <= end_date
    ]


def build_vibe_chart(
    entries: list,
    *,
    empty_message: str = "Submit your first entry to start tracking your vibe",
):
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
                    "text": empty_message,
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


def score_color(vibe_score: int) -> str:
    if vibe_score < 40:
        return "#ef4444"
    if vibe_score <= 70:
        return "#eab308"
    return "#22c55e"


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


def main() -> None:
    st.set_page_config(page_title="NYTechWeek '26 Cursor Hackathon app", layout="wide", page_icon="📓")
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
        entries = st.session_state.entries
        if entries:
            min_date, max_date = get_entry_date_bounds(entries)
            date_col_start, date_col_end = st.columns(2)
            with date_col_start:
                start_date = st.date_input(
                    "Start date",
                    value=min_date,
                    min_value=min_date,
                    max_value=max_date,
                )
            with date_col_end:
                end_date = st.date_input(
                    "End date",
                    value=max_date,
                    min_value=min_date,
                    max_value=max_date,
                )
            chart_entries = filter_entries_by_date_range(entries, start_date, end_date)
            if len(chart_entries) < len(entries):
                st.caption(f"Showing {len(chart_entries)} of {len(entries)} entries")
            empty_message = "No entries in this date range"
        else:
            chart_entries = []
            empty_message = "Submit your first entry to start tracking your vibe"

        st.plotly_chart(
            build_vibe_chart(chart_entries, empty_message=empty_message),
            width="stretch",
            config={"displayModeBar": False},
        )

    render_history(st.session_state.entries)


if __name__ == "__main__":
    main()
