#!/bin/bash
# RIFT Pipeline Manager - Launch Script
# ─────────────────────────────────────
# Prerequisites:
#   1. Python 3.10+
#   2. ComfyUI running on port 8188 (for concept art generation)
#   3. API keys configured in the web UI

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "  ██████╗ ██╗███████╗████████╗"
echo "  ██╔══██╗██║██╔════╝╚══██╔══╝"
echo "  ██████╔╝██║█████╗     ██║   "
echo "  ██╔══██╗██║██╔══╝     ██║   "
echo "  ██║  ██║██║██║        ██║   "
echo "  ╚═╝  ╚═╝╚═╝╚═╝        ╚═╝   "
echo ""
echo "  Pipeline Manager"
echo "  ─────────────────"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "ERROR: python3 not found. Install Python 3.10+."
    exit 1
fi

# Create venv if needed
if [ ! -d "venv" ]; then
    echo "[1/3] Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    echo "[2/3] Installing dependencies..."
    pip install -q -r requirements.txt
else
    source venv/bin/activate
    echo "[✓] Virtual environment ready"
fi

# Create directories
mkdir -p outputs concepts models3d static

echo "[3/3] Starting server on http://localhost:8000"
echo ""
echo "  Open your browser to: http://localhost:8000"
echo ""
echo "  Pipeline flow:"
echo "    1. Configure API keys (Claude, Meshy) in the UI"
echo "    2. Select a unit from the sidebar"
echo "    3. Generate a prompt with Claude → approve"
echo "    4. Concept art auto-generates in ComfyUI → approve"
echo "    5. 3D model auto-generates via Meshy API → approve"
echo "    6. Auto-rig → export"
echo ""
echo "  Make sure ComfyUI is running at http://127.0.0.1:8188"
echo "  Press Ctrl+C to stop."
echo ""

python3 app.py
