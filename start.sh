#!/bin/bash
# start.sh — Start both backend and frontend for local development
# Usage: bash start.sh

set -e

# Resolve the project root once — before any cd changes the working directory
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo ""
echo "🧬 PostIQ — Starting local dev servers"
echo "======================================"

# ── Backend ───────────────────────────────────────────────────────────────────
echo ""
echo "▶ Starting FastAPI backend on http://localhost:8000"
cd "$SCRIPT_DIR/backend"

if [ ! -f ".env" ]; then
  echo "⚠️  No .env found — copying from .env.example"
  cp .env.example .env
  echo "   Please fill in your API keys in backend/.env before running!"
fi

source .venv/bin/activate
python -c "from src.memory.tracker import init_db; init_db(); print('  ✅ Database initialized')"
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

# ── Frontend ──────────────────────────────────────────────────────────────────
echo ""
echo "▶ Starting Next.js frontend on http://localhost:3000"
cd "$SCRIPT_DIR/frontend"

if [ ! -f ".env.local" ]; then
  echo "⚠️  No .env.local found — copying from .env.example"
  cp .env.example .env.local
  echo "   Please fill in GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, and NEXTAUTH_SECRET!"
fi

npm run dev &
FRONTEND_PID=$!

echo ""
echo "======================================"
echo "✅ PostIQ running!"
echo "   Frontend  →  http://localhost:3000"
echo "   Backend   →  http://localhost:8000"
echo "   API Docs  →  http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers."
echo ""

# Wait for Ctrl+C
trap "echo ''; echo 'Stopping...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" INT
wait
