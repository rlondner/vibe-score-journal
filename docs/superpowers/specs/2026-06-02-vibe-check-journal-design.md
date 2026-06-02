# Vibe Check Journal — Design Spec

**Date:** 2026-06-02  
**Status:** Approved  
**Scope:** Single-file Streamlit app with Gemini-powered journal analysis

## Overview

Vibe Check Journal is a personal journaling app where users write free-form entries, submit them for AI analysis, and track their emotional vibe over time. Each submission returns a vibe score (1–100), three detected emotions, and either a sarcastic roast or a motivational toast — depending on user-selected mode.

## Decisions Summary

| Decision | Choice |
|---|---|
| Commentary mode | User picks Roast / Toast / Surprise me before submit |
| Surprise me behavior | 50/50 random coin flip to roast or toast |
| Entry frequency | Unlimited; every submit adds a new chart point |
| API key | Environment variable via `.env` (`GEMINI_API_KEY`) |
| History browsing | Full history with expandable cards (entry text + all analysis) |
| Layout | Two columns on wide screens (journal left, chart right); stacked on narrow |
| Architecture | Pure single-file monolith in `app.py` |

## File Structure

```
app.py              # entire application
history.json        # auto-created on first submit (gitignored)
.env                # GEMINI_API_KEY=... (gitignored)
.env.example        # template only
requirements.txt    # dependencies
.gitignore          # .env, history.json, venv/
```

## Data Model

`history.json` stores an array of entries. UI displays newest first; chart plots chronologically.

```json
{
  "entries": [
    {
      "id": "2026-06-02T14:30:00.000Z",
      "timestamp": "2026-06-02T14:30:00.000Z",
      "entry_text": "Full journal text...",
      "vibe_score": 72,
      "emotions": ["anxious", "hopeful", "tired"],
      "commentary_type": "roast",
      "commentary": "Your day sounds like a Netflix documentary about coping.",
      "mode_selected": "surprise"
    }
  ]
}
```

**Field definitions:**
- `id` — ISO 8601 timestamp, used as unique identifier
- `timestamp` — same as `id`; used for chart x-axis
- `entry_text` — raw journal text submitted by user
- `vibe_score` — integer 1–100 from Gemini
- `emotions` — exactly 3 emotion strings
- `commentary_type` — resolved type: `"roast"` or `"toast"` (after surprise coin flip)
- `commentary` — the roast or toast text
- `mode_selected` — what the user picked: `"roast"`, `"toast"`, or `"surprise"`

## Architecture

Single-file monolith (`app.py`) containing:

1. **Constants/config block** — model name, file paths, CSS theme variables
2. **Helper functions** — load/save history, call Gemini, validate response, resolve mode
3. **UI rendering** — layout, input, results, chart, history expanders
4. **Custom CSS** — injected via `st.markdown` for dark modern theme

**Session state:** `st.session_state.entries` holds the in-memory history list. Loaded from disk on cold start; synced to `history.json` after each successful submit.

**Atomic writes:** Write to a temp file, then rename to `history.json` to prevent partial writes on crash.

## Gemini Integration

**Model:** `gemini-2.0-flash` (configurable constant at top of file)

**API key:** Loaded via `python-dotenv` from `.env` → `GEMINI_API_KEY`. If missing, show error banner and disable submit.

**Flow per submit:**
1. Validate entry is non-empty whitespace
2. Resolve commentary type from user mode (coin flip if `surprise`)
3. Call Gemini with journal text + resolved type
4. Parse structured JSON response
5. Validate and clamp fields
6. Append to session state and flush to disk

**Prompt includes:**
- Journal entry text (truncated to ~4000 chars if very long)
- Resolved commentary type (`roast` or `toast`)
- Instructions for tone (roast: sarcastic/witty, never cruel; toast: warm/motivational/specific)
- Required JSON schema

**Structured output:** Gemini JSON response mode (`response_mime_type="application/json"`):

```json
{
  "vibe_score": 72,
  "emotions": ["anxious", "hopeful", "tired"],
  "commentary": "One-liner roast or toast..."
}
```

**Post-parse validation:**
- `vibe_score` clamped to 1–100
- `emotions` normalized to exactly 3 strings
- `commentary` must be non-empty; fallback message if blank

**Error handling:**
- API failure → `st.error`, entry not saved
- Malformed JSON → one retry; if still bad, show error
- Loading state → `st.spinner` + disabled submit button

## UI Layout

**Page config:** `st.set_page_config(page_title="Vibe Check Journal", layout="wide", page_icon="📓")`

**Header:** Title + tagline ("Write it out. Get your vibe score. Take the roast or toast.")

**Wide screen — `st.columns([3, 2])`:**

| Left column | Right column |
|---|---|
| Mode picker (radio: Roast / Toast / Surprise me) | Plotly vibe score line chart |
| Text area | Empty state if no entries |
| Submit button ("Check My Vibe") | |
| Results card (score, emotions, commentary) | |

**Narrow screen:** Columns stack naturally — journal on top, chart below.

**Full width below columns — Journal History:**
- Expandable `st.expander` per entry, newest first
- Label: `{date} · Score: {n} · {emotion1}, {emotion2}, {emotion3}`
- Inside: full entry text, commentary, mode used, timestamp

**Results card (after submit):**
- Large vibe score, color-coded: red < 40, yellow 40–70, green > 70
- 3 emotion pills (styled badges)
- Commentary in quote-style card with icon (🔥 roast / 🥂 toast)

**Chart (Plotly):**
- X-axis: timestamp, Y-axis: vibe score (1–100)
- Hover: score + top emotion
- Reference line at score 50
- Fixed height ~400px, minimal chrome (no toolbar)
- Empty state: "Submit your first entry to start tracking your vibe"

## Visual Style

Dark modern theme via injected CSS:

- Background: `#0f0f0f`
- Card surfaces: `#1a1a2e`
- Accent: purple → pink gradient on buttons and score highlights
- Rounded corners, subtle box shadows
- Emotion pills as small colored badges
- Hide default Streamlit footer/menu clutter

## Persistence

**Startup:**
- Load `history.json` into `st.session_state.entries`
- Missing file → empty list
- Corrupt JSON → warning banner, start with empty list

**On successful submit:**
1. Build entry object with all fields
2. Prepend to `st.session_state.entries`
3. Atomic write to `history.json`

**Out of scope for v1:**
- Delete individual entries
- Export/download history
- Edit past entries
- Multi-user support
- Pagination (fine at personal journal scale)

## Dependencies

```
streamlit>=1.32.0
google-generativeai>=0.8.0
plotly>=5.18.0
python-dotenv>=1.0.0
```

## Running

```bash
pip install -r requirements.txt
cp .env.example .env   # add GEMINI_API_KEY
streamlit run app.py
```

## Edge Cases

| Case | Behavior |
|---|---|
| Empty/whitespace entry | Block submit, inline hint |
| Missing API key | Top banner, submit disabled |
| Gemini timeout/error | Error toast, entry not saved |
| First use (no history) | Empty chart message |
| Very long entry (5000+ chars) | Allow; truncate to ~4000 chars in prompt |
| Rapid double-submit | Button disabled during spinner |
| Corrupt history.json | Warning, fresh start |

## Manual Test Checklist

- [ ] Submit with Roast mode
- [ ] Submit with Toast mode
- [ ] Submit with Surprise me mode (verify random roast/toast)
- [ ] Verify `history.json` persists across app restart
- [ ] Verify chart updates with multiple entries
- [ ] Verify history expanders show full entry + analysis
- [ ] Verify missing API key shows banner
- [ ] Verify empty entry blocked
- [ ] Resize browser — columns stack on narrow width
