# RIFT Pipeline Manager

AI-driven asset pipeline for the RIFT RTS game.
Fully automated: Prompt → Concept Art → 3D Model → Rig → Export.

## Quick Start

```bash
tar -xzf rift-pipeline.tar.gz
cd rift-pipeline
chmod +x start.sh
./start.sh
```

Open http://localhost:8000 in your browser.

## Requirements

- Python 3.10+
- ComfyUI running at http://127.0.0.1:8188 (for concept art generation)
- API keys:
  - **Claude API key** (for prompt refinement) — get from console.anthropic.com
  - **Meshy API key** (for 3D model generation) — get from meshy.ai
  - Optional: Tripo API key as alternative to Meshy

## How It Works

1. **Select a unit** from the sidebar (38 units across 3 factions)
2. **Generate prompt** — Claude analyzes the unit and creates an optimized Stable Diffusion prompt
3. **Review & approve** — Edit the prompt if needed, then approve
4. **Concept art auto-generates** — Sends to your local ComfyUI, generates 4 variations
5. **Select & approve** — Pick the best concept, approve to continue
6. **3D model auto-generates** — Sends to Meshy API for image-to-3D conversion
7. **Review 3D model** — Download and inspect the .glb file
8. **Auto-rig & export** — Final asset ready for engine import

Each approval triggers the next stage automatically.

## Manual Concept Art Upload

If ComfyUI isn't running, you can generate concept art anywhere (Midjourney, Leonardo, etc.)
and upload it directly through the UI. The pipeline continues from there.

## File Structure

```
rift-pipeline/
├── app.py              # FastAPI backend + pipeline orchestration
├── static/index.html   # Frontend dashboard
├── requirements.txt    # Python dependencies
├── start.sh           # Launch script
├── concepts/          # Generated concept art (auto-created)
├── models3d/          # Generated 3D models (auto-created)
├── outputs/           # Final exports (auto-created)
└── pipeline_state.json # Persisted state (auto-created)
```

## API Endpoints

- `GET /api/factions` — Unit roster data
- `GET /api/state` — Current pipeline state
- `POST /api/config` — Update API keys
- `POST /api/generate-prompt` — Trigger Claude prompt generation
- `POST /api/approve` — Approve current stage → auto-advances
- `POST /api/reject` — Reject & regenerate current stage
- `POST /api/upload-concept/{faction}/{unit}` — Upload concept art manually
