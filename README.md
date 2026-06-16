![Vibe Check Journal](repo_header.png)

# Vibe Check Journal

A single-file Streamlit app that turns daily journal entries into a vibe score, emotion breakdown, and either a sarcastic roast or a motivational toast — powered by Google's Gemini API.

Write how your day went, pick your commentary mode, and watch your emotional trends build over time on a Plotly chart.

## Features

- **Journal input** — free-form text area for daily entries
- **AI analysis** — Gemini returns:
  - Vibe score (1–100)
  - Top 3 emotions
  - A roast or toast tailored to your entry
- **Commentary modes**
  - **Roast** — sarcastic, witty (never cruel)
  - **Toast** — warm and motivational
  - **Surprise me** — 50/50 coin flip between roast and toast
- **Vibe trends chart** — Plotly line chart of scores over time
- **Journal history** — expandable cards with full entry text and analysis
- **Local persistence** — entries saved to disk (`history.json` by default, configurable via `HISTORY_PATH`)

[Demo video](demo_video.mp4)

## Prerequisites

- Python 3.11+
- A [Google AI Studio](https://aistudio.google.com/apikey) API key

## Configuration

1. Copy the example env file:

   ```bash
   cp .env.example .env
   ```

2. Open `.env` and set your API key:

   ```
   GEMINI_API_KEY=your_api_key_here
   ADMIN_PASSWORD=your_admin_password_here
   ```

   Get a key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey).

   Login uses username **`admin`** and the password from `ADMIN_PASSWORD`.

3. Optional — set where journal history is stored:

   ```
   HISTORY_PATH=history.json
   ```

   Defaults to `history.json` in the app directory. Use an absolute path (e.g. `/data/history.json`) when mounting persistent storage.

`.env` and `history.json` are gitignored — your key and journal data stay local.

## Deploy on Railway

The repo includes a `railway.toml` with the Streamlit start command. In your Railway service:

1. Set **Variables**:
   - `GEMINI_API_KEY` — your Gemini API key
   - `ADMIN_PASSWORD` — password for the login screen (username is `admin`)
   - `HISTORY_PATH` — e.g. `/data/history.json` (see step 2)

2. Add a **Volume** mounted at `/data` so journal entries survive redeploys.

3. Connect the GitHub repo and deploy. Railway assigns a public URL under **Networking**.

Without a volume, history is stored on ephemeral disk and is lost on restart or redeploy.

## Run locally

1. Create and activate a virtual environment (recommended):

   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # macOS / Linux
   source venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Start the app:

   ```bash
   streamlit run app.py
   ```

4. Open the URL shown in the terminal (usually `http://localhost:8501`).

Sign in with username **admin** and your `ADMIN_PASSWORD`. If `GEMINI_API_KEY` is missing, the app shows an error banner and disables the submit button.

## Usage

1. Choose **Roast**, **Toast**, or **Surprise me**.
2. Write your journal entry in the text area.
3. Click **Check My Vibe**.
4. View your score, emotions, and commentary in the results card.
5. Track trends in the chart on the right (or below on narrow screens).
6. Browse past entries in **Journal History** at the bottom.

Each submit adds a new entry with a timestamp. There is no limit on entries per day.

## Project structure

```
app.py              # Entire application (UI + logic)
history.json        # Saved entries (default path; override with HISTORY_PATH)
.env                # API key (you create this)
.env.example        # Template for .env
railway.toml        # Railway start command
requirements.txt    # Python dependencies
tests/              # Unit tests for helper functions
```

## Run tests

```bash
pytest tests/test_helpers.py -v
```

## Notes

- The app uses the [`google-genai`](https://github.com/googleapis/python-genai) SDK and the `gemini-2.5-flash` model by default (configurable via `MODEL_NAME` in `app.py`).
- Journal entries are sent to Google's Gemini API for analysis. Do not use this app with sensitive data you would not send to a third-party AI service.
