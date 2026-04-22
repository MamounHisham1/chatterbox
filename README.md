# Chatterbox TTS

AI-powered text-to-speech platform built with [Chatterbox TTS](https://github.com/resemble-ai/chatterbox) by Resemble AI. Type text, pick an emotion, optionally clone a voice, and generate natural-sounding speech through a clean web interface.

## Features

- **Text-to-Speech** — Convert any text to natural audio with a single click
- **Emotion Presets** — Choose from Neutral, Happy, Sad, or Dramatic delivery styles
- **Voice Cloning** — Upload a short audio sample (5–10 seconds) to clone any voice
- **Long Text Support** — Text over 250 characters is automatically split at sentence boundaries and stitched back together
- **Generation History** — Browse, replay, and download all previously generated audio
- **Real-time Status** — Live API health indicator with model loading state
- **GPU Acceleration** — Automatically uses CUDA when available, falls back to CPU

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.10+, FastAPI, PyTorch, Chatterbox TTS |
| Frontend | Vue 3, Vite, Tailwind CSS 4, Axios |
| API | REST with auto-generated [Swagger docs](http://localhost:8000/docs) |

## Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- **[uv](https://docs.astral.sh/uv/)** — Python package manager (`pip install uv`)
- **~2 GB disk** — for PyTorch and the Chatterbox model weights (auto-downloaded on first run)

> **GPU users:** Install CUDA toolkit and the GPU version of PyTorch. See [PyTorch Get Started](https://pytorch.org/get-started/locally/) for the right wheel.

## Quick Start

### Option A: One-command setup

```bash
chmod +x setup.sh
./setup.sh
```

### Option B: Manual setup

**1. Backend**

```bash
cd backend

# Create virtual environment
uv venv

# Install PyTorch (CPU)
uv pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu

# Install dependencies
uv pip install fastapi "uvicorn[standard]" python-multipart soundfile numpy
uv pip install chatterbox-tts

cd ..
```

**2. Frontend**

```bash
cd frontend
npm install
cd ..
```

## Running the App

You need two terminals — one for the backend and one for the frontend.

**Terminal 1 — Backend:**

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload
```

**Terminal 2 — Frontend:**

```bash
cd frontend
npm run dev
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/docs |

The first backend startup downloads the Chatterbox model (~500 MB). Subsequent starts load it from cache.

## Usage

1. Open http://localhost:5173
2. Type or paste the text you want spoken
3. Pick an emotion (Neutral, Happy, Sad, Dramatic)
4. Optionally upload a voice sample for cloning — drag & drop or click the upload area
5. Click **Generate Speech**
6. Listen, download, or find it later in the History panel

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Server status, device, model state |
| `POST` | `/generate` | Generate speech from text |
| `POST` | `/upload-voice` | Upload a voice sample for cloning |
| `GET` | `/voices` | List uploaded voice samples |
| `GET` | `/audio/{filename}` | Serve a generated audio file |
| `GET` | `/history` | List all generated audio files |

### Example: Generate speech

```bash
curl -X POST http://localhost:8000/generate \
  -F "text=Hello, welcome to Chatterbox!" \
  -F "emotion=happy"
```

### Example: Upload a voice sample

```bash
curl -X POST http://localhost:8000/upload-voice \
  -F "file=@my-voice.wav"
```

### Example: Generate with voice clone

```bash
curl -X POST http://localhost:8000/generate \
  -F "text=This is a cloned voice speaking." \
  -F "emotion=neutral" \
  -F "voice_id=<voice_id_from_upload>"
```

## Project Structure

```
chatterbox/
├── backend/
│   ├── app/
│   │   └── main.py          # FastAPI server, model loading, all endpoints
│   ├── outputs/              # Generated .wav files (gitignored)
│   ├── voices/               # Uploaded voice samples (gitignored)
│   └── pyproject.toml        # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── App.vue           # Main UI component
│   │   ├── main.js           # Vue entry point
│   │   └── assets/main.css   # Tailwind import
│   ├── index.html
│   ├── package.json
│   └── vite.config.js        # Vite config with API proxy
├── setup.sh                  # Automated setup script
├── .gitignore
└── README.md
```

## Notes

- **CPU mode** is slow — expect 30+ seconds per chunk. A GPU makes it near-real-time.
- The model auto-downloads to `~/.cache/huggingface/` on first run.
- Generated audio and uploaded voices are stored locally in `backend/outputs/` and `backend/voices/` — both are gitignored.
- Supported audio formats for voice upload: WAV, MP3, FLAC, OGG, M4A.
