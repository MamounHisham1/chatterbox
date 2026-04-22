import uuid
import logging
from pathlib import Path

import torch
import torchaudio
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

logger = logging.getLogger("chatterbox")
logging.basicConfig(level=logging.INFO)

BASE_DIR = Path(__file__).resolve().parent.parent
VOICES_DIR = BASE_DIR / "voices"
OUTPUTS_DIR = BASE_DIR / "outputs"
VOICES_DIR.mkdir(exist_ok=True)
OUTPUTS_DIR.mkdir(exist_ok=True)

app = FastAPI(title="Chatterbox TTS Platform")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MODEL = None
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

EMOTION_PRESETS = {
    "neutral": {"exaggeration": 0.5, "temperature": 0.8, "cfg_weight": 0.5},
    "happy": {"exaggeration": 0.75, "temperature": 0.9, "cfg_weight": 0.5},
    "sad": {"exaggeration": 0.3, "temperature": 0.7, "cfg_weight": 0.7},
    "dramatic": {"exaggeration": 1.0, "temperature": 1.0, "cfg_weight": 0.5},
}


def get_model():
    global MODEL
    if MODEL is None:
        logger.info("Loading ChatterboxTTS model on %s...", DEVICE)
        from chatterbox.tts import ChatterboxTTS
        MODEL = ChatterboxTTS.from_pretrained(device=DEVICE)
        if hasattr(MODEL, "patched_model") and MODEL.patched_model is not None:
            MODEL.patched_model.alignment_stream_analyzer = None
        logger.info("Model loaded.")
    return MODEL


@app.on_event("startup")
def startup():
    logger.info("Server starting. Device: %s", DEVICE)
    try:
        get_model()
    except Exception as e:
        logger.error("Failed to load model on startup: %s", e)
        logger.info("Model will be lazy-loaded on first request.")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "device": DEVICE,
        "model_loaded": MODEL is not None,
    }


@app.post("/generate")
def generate(
    text: str = Form(...),
    emotion: str = Form("neutral"),
    voice_id: str | None = Form(None),
):
    if not text.strip():
        raise HTTPException(400, "Text cannot be empty")

    model = get_model()

    voice_path = None
    if voice_id:
        candidate = VOICES_DIR / voice_id
        if candidate.exists() and candidate.is_file():
            voice_path = str(candidate)
        else:
            raise HTTPException(404, f"Voice sample '{voice_id}' not found")

    preset = EMOTION_PRESETS.get(emotion, EMOTION_PRESETS["neutral"])

    # Split long text into sentences at punctuation boundaries
    chunks = split_text(text, max_chars=250)
    audio_parts: list[torch.Tensor] = []

    for i, chunk in enumerate(chunks):
        logger.info("Generating chunk %d/%d: %s...", i + 1, len(chunks), chunk[:50])
        try:
            gen_kwargs = {
                "exaggeration": preset["exaggeration"],
                "temperature": preset["temperature"],
                "cfg_weight": preset["cfg_weight"],
            }
            if voice_path:
                gen_kwargs["audio_prompt_path"] = voice_path
            wav = model.generate(chunk, **gen_kwargs)
            audio_parts.append(wav.squeeze(0).cpu())
        except Exception as e:
            logger.error("Generation failed on chunk %d: %s", i + 1, e)
            raise HTTPException(500, f"Audio generation failed: {e}")

    # Merge chunks
    if len(audio_parts) > 1:
        merged = torch.cat(audio_parts, dim=0)
    else:
        merged = audio_parts[0]

    filename = f"{uuid.uuid4().hex}.wav"
    out_path = OUTPUTS_DIR / filename
    torchaudio.save(str(out_path), merged.unsqueeze(0), model.sr)

    logger.info("Saved: %s", filename)
    return {"filename": filename, "url": f"/audio/{filename}"}


@app.post("/upload-voice")
def upload_voice(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(400, "No file provided")

    allowed = {".wav", ".mp3", ".flac", ".ogg", ".m4a"}
    ext = Path(file.filename).suffix.lower()
    if ext not in allowed:
        raise HTTPException(400, f"Unsupported format. Allowed: {', '.join(allowed)}")

    content = file.file.read()
    if len(content) < 1000:
        raise HTTPException(400, "Audio file too small")

    filename = f"{uuid.uuid4().hex}{ext}"
    path = VOICES_DIR / filename
    path.write_bytes(content)

    logger.info("Voice uploaded: %s (%d bytes)", filename, len(content))
    return {"voice_id": filename, "size": len(content)}


@app.get("/audio/{filename}")
def get_audio(filename: str):
    path = OUTPUTS_DIR / filename
    if not path.exists():
        raise HTTPException(404, "Audio file not found")
    return FileResponse(str(path), media_type="audio/wav", filename=filename)


@app.get("/voices")
def list_voices():
    voices = []
    for f in sorted(VOICES_DIR.iterdir()):
        if f.is_file() and f.suffix.lower() in {".wav", ".mp3", ".flac", ".ogg", ".m4a"}:
            voices.append({"voice_id": f.name, "size": f.stat().st_size})
    return {"voices": voices}


@app.get("/history")
def history():
    files = []
    for f in sorted(OUTPUTS_DIR.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        if f.is_file() and f.suffix == ".wav":
            files.append({
                "filename": f.name,
                "url": f"/audio/{f.name}",
                "size": f.stat().st_size,
                "created": f.stat().st_mtime,
            })
    return {"files": files}


def split_text(text: str, max_chars: int = 250) -> list[str]:
    """Split text into chunks at sentence boundaries."""
    if len(text) <= max_chars:
        return [text]

    chunks = []
    remaining = text
    while remaining:
        if len(remaining) <= max_chars:
            chunks.append(remaining)
            break

        # Try to split at sentence-ending punctuation
        split_pos = -1
        for punct in [". ", "! ", "? ", "; ", ", ", " "]:
            pos = remaining[:max_chars].rfind(punct)
            if pos > 0:
                split_pos = pos + len(punct)
                break

        if split_pos <= 0:
            split_pos = max_chars

        chunks.append(remaining[:split_pos])
        remaining = remaining[split_pos:]

    return chunks
