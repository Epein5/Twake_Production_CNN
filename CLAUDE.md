# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Twake Production Automation generates AI-driven skit videos featuring three Nepali-speaking characters (Sere, Sarki, Blue) discussing tech interview topics. It orchestrates a daily pipeline: fetch topics from Supabase → generate scripts via LLM → synthesize voice audio via ElevenLabs → compose video with MoviePy → upload to Google Drive → log metadata to Google Sheets.

## Running the Application

```bash
# Start the FastAPI server (runs on 0.0.0.0:8001)
python main.py

# Manually trigger the daily pipeline
curl http://localhost:8001/run-daily
```

The daily job is also auto-scheduled via APScheduler at 19:53 (7:53 PM) daily.

## Architecture

**Execution flow:** `main.py` (FastAPI + APScheduler) → `services/daily_funcion.py` (orchestrator) → utils modules

**Key modules:**
- `config.py` — `Settings` class loading all env vars via `python-dotenv`
- `services/daily_funcion.py` — Main pipeline: iterates topics, generates scripts, creates videos, uploads results (note: filename has a typo, `funcion` not `function`)
- `utils/dialog.py` — Calls Grok-3 via Azure AI endpoint, parses JSON from LLM response with fallback handling
- `utils/video_generator.py` — Orchestrates ElevenLabs TTS, MoviePy video composition, duration syncing, 720p upscaling, background music mixing, and Drive upload
- `utils/prompts.py` — `template_one_prompt` template with `{topic}` placeholder; defines character/clip mappings and Nepali dialogue style rules
- `utils/get_topics.py` — Queries Supabase `ai_ml_topics` table filtered by today's date
- `utils/auth.py` — Google OAuth2 with token caching (`token.json`), scopes for Drive + Sheets
- `utils/drive_upload.py` — Uploads MP4 to a specific Google Drive folder
- `utils/sheets_upload.py` — Appends video URL + title rows to a Google Sheet

**Character → Voice/Clip mapping:**
- Sere → `SHIVANK_ID` voice, `sere_blue_talking.mp4` clip
- Sarki → `SRIKANT_ID` voice, `sarki_solo_talking.mp4` clip
- Blue → `JEET_ID` voice, `Hoina_ho_sere.mp4` clip
- Final scene always uses `all_three_black_shadow.mp4`

## Environment Setup

Requires a `.env` file with:
- `AZURE_API_KEY`, `AZURE_ENDPOINT`, `AZURE_API_VERSION`, `AZURE_DEPLOYMENT` — LLM API access
- `ELEVENLABS_API_KEY` — TTS audio generation
- `SHIVANK_ID`, `SRIKANT_ID`, `JEET_ID` — ElevenLabs voice IDs for each character
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` — Database access

Google APIs require `credentials.json` (OAuth client) in project root. First run triggers browser-based auth flow that generates `token.json`.

## Dependencies

Python 3.12+. Key packages: `fastapi`, `uvicorn`, `apscheduler`, `elevenlabs`, `moviepy`, `pydub`, `supabase`, `google-api-python-client`, `google-auth-oauthlib`, `requests`, `python-dotenv`, `numpy`.

No `requirements.txt` exists — dependencies are installed directly in the venv at `./venv/`.

## Important Patterns

- The LLM (Grok-3 via Azure) returns JSON scripts that are cleaned with regex-based extraction in `clean_json_response()`. If parsing fails completely, a hardcoded Nepali fallback script is used.
- ElevenLabs calls use retry logic (3 attempts, 2s delay) since TTS can be flaky.
- Video clips loop/trim automatically to match audio duration. All clips are upscaled to minimum 720p.
- Background music is mixed at 10% volume over the final concatenated video.
- Temporary audio files go to `temp_audio/`, temporary video to system temp dir. Both are cleaned up after upload.
- Hard-coded absolute paths exist in `video_generator.py` for template clips, ending video, and background music.
