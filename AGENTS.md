# StrumChord — Project Guide for Agents

## Stack

- **Frontend**: Nuxt 4 + Vue 3 + Pinia + Tailwind CSS
- **Backend**: FastAPI + SQLite + librosa + yt-dlp
- **Testing**: pytest (backend), Playwright Agent CLI (E2E)

## System Dependencies

```bash
# Required tools (install if missing):
npm install -g @playwright/cli@latest    # E2E testing
# Deno and FFmpeg should be in PATH for yt-dlp audio extraction
```

## Quick Start

### One command (recommended)

```bash
pnpm dev              # Both servers via concurrently
```

### Windows (PowerShell)

```powershell
.\dev.ps1             # Both servers (wrapper around pnpm dev)
.\dev.ps1 -Analyze    # Servers + test analysis
```

### Manual (two terminals)

```bash
# Terminal 1 — Backend (Python)
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 — Frontend (Nuxt)
cd frontend
pnpm run dev
```

Open `http://localhost:3000` (frontend), API at `http://localhost:8000`. Press Ctrl+C in the terminal to stop all servers.

## Run Tests

```bash
# Backend tests (pytest)
cd backend
.venv\Scripts\python.exe -m pytest tests/ -v

# With coverage
.venv\Scripts\python.exe -m pytest tests/ -v --tb=short
```

## Project Structure

```
strumchord/
├── frontend/          # Nuxt 4 (app/ directory)
│   ├── app/
│   │   ├── pages/     # Routes
│   │   ├── components/ # Vue components (auto-imported)
│   │   ├── composables/ # useYouTube logic
│   │   ├── stores/    # Pinia store
│   │   └── services/  # API client + mock data
│   ├── .playwright/   # Playwright CLI config
│   └── nuxt.config.ts
├── backend/           # FastAPI
│   ├── app/
│   │   ├── routers/   # API endpoints
│   │   ├── services/  # yt-dlp, librosa, chord detector
│   │   ├── models.py  # SQLAlchemy
│   │   └── schemas.py # Pydantic
│   ├── tests/         # pytest suite
│   └── .venv/         # Python virtual env
└── docs/
    └── sdd.md         # Full design document
```

## Key Commands

```bash
# Root — both servers (recommended)
pnpm dev                          # Backend + Frontend via concurrently

# Frontend
pnpm --dir frontend run dev       # Dev server (:3000)
pnpm --dir frontend run build     # Production build

# Backend
cd backend && .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# Tests
cd backend && .venv\Scripts\python.exe -m pytest tests/ -v

# Playwright E2E (after starting frontend)
playwright-cli open http://localhost:3000
playwright-cli fill <ref> "https://youtube.com/watch?v=..."
playwright-cli click <ref>
playwright-cli snapshot
```

## Package Manager

This project uses **pnpm** for frontend and **uv** (with venv) for backend Python deps.

- Install frontend deps: `pnpm --dir frontend install`
- Install backend deps: `cd backend && uv pip install -r requirements.txt`
- Add backend test deps: `uv pip install pytest httpx`

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/analyze` | Analyze YouTube URL → chords |

## State: Fase 3 (Integration) ✅

- Fase 1 ✅ — Frontend MVP with mock data
- Fase 2 ✅ — Backend Core (FastAPI + yt-dlp + librosa)
- Fase 3 ✅ — Connect frontend → backend (set `useMock=false`)
- Fase 4 ⬜ — Deploy
