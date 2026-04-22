#!/usr/bin/env bash
set -euo pipefail

echo "=== Chatterbox TTS Platform Setup ==="

# Backend setup
echo ""
echo "[1/3] Setting up Python backend..."
cd backend

if [ ! -d ".venv" ]; then
    uv venv
fi

echo "Installing PyTorch (CPU)..."
uv pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu

echo "Installing FastAPI and dependencies..."
uv pip install fastapi uvicorn[standard] python-multipart soundfile numpy

echo "Installing Chatterbox TTS..."
uv pip install chatterbox-tts 2>/dev/null || {
    echo "chatterbox-tts not on PyPI, installing from GitHub..."
    uv pip install "git+https://github.com/resemble-ai/chatterbox.git"
}

cd ..

# Frontend setup
echo ""
echo "[2/3] Setting up Vue frontend..."
cd frontend
npm install
cd ..

# Create directories
mkdir -p backend/voices backend/outputs

echo ""
echo "[3/3] Setup complete!"
echo ""
echo "To start the platform:"
echo "  Terminal 1: cd backend && source .venv/bin/activate && uvicorn app.main:app --reload"
echo "  Terminal 2: cd frontend && npm run dev"
echo ""
echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:5173"
echo "API docs: http://localhost:8000/docs"
