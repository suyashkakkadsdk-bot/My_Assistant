# Jarvis v1

A Windows personal AI assistant that chats in friendly **Hinglish** (Roman Hindi),
powered by **NVIDIA Nemotron** via the OpenAI SDK.

## What it does

- **Brain** (`brain.py`): Conversation loop with short-term memory (last 10 messages),
  tool-calling support, and a Hinglish system prompt. Uses NVIDIA's
  `nvidia/nemotron-3.5-lightning-30b-a3b` at `https://integrate.api.nvidia.com/v1`.
- **Tools** (`tools.py`): OpenAI-compatible JSON schemas + implementations for
  `open_vscode`, `open_url`, `search_youtube`, `take_screenshot`, and
  `get_current_time`.
- **Voice** (`voice.py`): TTS via `edge-tts` (Indian Hindi male voice
  `hi-IN-MadhurNeural`) played through `pygame`, with temp MP3 cleanup. STT via
  `SpeechRecognition` (`en-IN`/`hi-IN`) with OnePlus/MME Bluetooth mic auto-select
  (`OnePlus Nord Buds 3 Pro`) and a 0.4s Bluetooth profile-switch pause.
- **CLI** (`main.py`): Choose Text Mode (type) or Voice Mode (press Enter to speak)
  at startup; Jarvis speaks every reply out loud in both modes. Supports `/memory`
  (view facts/notes) and `/clear` (clear chat history only) in Text Mode.

## Persistent memory

- **Memory** (`memory.py`): Local SQLite database (`jarvis_memory.db`, gitignored) that
  persists across restarts using only Python's built-in `sqlite3` (no new pip packages).
  Stores:
  - `facts` — key/value personal facts (normalized keys, upsert, search, delete)
  - `notes` — tasks/reminders with add/list/complete
  - `chat_history` — plain-text user/assistant turns (tool schemas are never stored)
- **Brain** injects `format_facts_for_prompt()` into the system prompt on every call,
  so newly saved facts apply immediately. Only final plain-text turns are persisted;
  intermediate tool-call messages stay in a per-turn temporary buffer.

## Power Windows Tools

- **Windows Tools** (`windows_tools.py`): 8 system-control tools backed by `psutil`,
  `pycaw`, `screen-brightness-control`, and `pyperclip` (all pinned in
  `requirements.txt`, installed into `venv`):
  - `get_system_status` — battery, CPU, RAM, free disk space
  - `control_volume` — get/set/up/down/mute/unmute/toggle_mute
  - `control_brightness` — get/set/up/down
  - `open_app` — strict allowlist of safe apps/folders
  - `get_clipboard` / `set_clipboard` — read/write clipboard (2000-char cap)
  - `search_files` — safe-folder filename search with time cap
  - `lock_screen` — lock Windows workstation

## Quick start (Windows)

```powershell
# 1. Create and activate a virtualenv
python -m venv venv
venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure secrets (never commit .env)
copy .env.example .env
# Edit .env and add your NVIDIA_API_KEY

# 4. Run
python main.py
```

## Files

- `main.py` — CLI entry point (text or voice mode)
- `brain.py` — LLM conversation + tool execution
- `tools.py` — Windows assistant tools + OpenAI schemas
- `voice.py` — edge-tts TTS + SpeechRecognition STT
- `memory.py` — persistent SQLite memory (facts, notes, chat history)
- `windows_tools.py` — Power Windows system-control tools
- `.env.example` — copy to `.env` and fill in your keys
- `requirements.txt` — pinned direct dependencies

## Notes

- `.env` and `venv/` are gitignored. Never commit real API keys.
- Pillow is optional (only needed for `take_screenshot`); the app runs without it.
