# StrumChord 🎸

**Pega un link de YouTube, obtené los acordes.** StrumChord descarga el audio de cualquier video, lo analiza con detección de acordes y beats, y te muestra una línea de tiempo sincronizada con la reproducción.

MVP funcional — tres detectores, tres vistas, todo andando.

---

## Features

- **Pega cualquier URL de YouTube** → extrae video + audio automáticamente
- **Detección de acordes** con 3 algoritmos intercambiables (Strategy Pattern)
- **Grid horizontal** con playhead sincronizado + auto-scroll
- **Grid vertical** con progreso por acorde
- **Beat grid** con downbeats y BPM detectado
- **Selector de detector** en UI — cambiás y re-analiza al toque
- **Caché por (video, detector)** — no re-descarga si ya se analizó
- **Mock data offline** para desarrollo sin backend

---

## Stack

| Capa | Tecnología |
|------|-----------|
| Frontend | Nuxt 4 + Vue 3 + Pinia + Tailwind CSS + YouTube IFrame API |
| Backend | FastAPI + SQLite + librosa + yt-dlp + PyTorch (BTC) |
| Detección | Template matching (librosa), Neural network (BTC), External (Chordino) |
| Testing | pytest (33 tests backend) |

---

## Detección de acordes

Tres estrategias implementadas con **Strategy Pattern** (backend + frontend se enteran via `GET /api/detectors`):

| Detector | Tipo | Calidades | Requisito |
|----------|------|-----------|-----------|
| **librosa** | Template matching (chroma CQT) | major, minor | Ninguno (viene con librosa) |
| **btc** | Bi-directional Transformer (PyTorch) | 14 qualities (major, minor, dim, aug, 7th, sus, etc.) | Checkpoint `.pt` descargado |
| **chordino** | Chordino (chord-extractor) | major, minor, 7th, dim, aug, sus | `chord-extractor` + vamp |

El factory (`chord_detection/factory.py`) registra cada detector. El frontend muestra solo los disponibles.

---

## Vistas del reproductor

Tres modos que se ciclan con un botón:

1. **Horizontal** — Timeline con bloques proporcionales, playhead rojo sincronizado, auto-scroll centrado
2. **Vertical** — Grid de tarjetas con barra de progreso por acorde
3. **Beat Grid** — Downbeats como hits visuales sincronizados

---

## Cómo empezar

```bash
# Requisitos: pnpm, Python 3.10+, FFmpeg en PATH

# Backend
cd backend
python -m venv .venv
.venv\Scripts\activate
uv pip install -r requirements.txt

# Frontend
cd frontend
pnpm install

# Todo junto (raíz del proyecto)
pnpm dev
```

Abrí `http://localhost:3000`, pegá una URL de YouTube y dale a **Analyze**.

---

## API

| Método | Ruta | Description |
|--------|------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/detectors` | Lista detectores disponibles |
| `POST` | `/api/analyze` | Analiza acordes `{ url, detector }` |
| `POST` | `/api/analyze/beats` | Analiza beats `{ url, beat_detector }` |

---

## Commits recientes

```
68b9191 — Initial MVP: Nuxt 4 + FastAPI + librosa + beat-synced playback
80a5689 — Horizontal timeline with playhead like ChordMiniApp
a143c2d — View toggle (horizontal/vertical), disable autoplay
aef82cf — Detector selection UI + Strategy Pattern backend
a62739f — BTC neural network chord detector
4d2a781 — Detector toggle button in chord display
69364b7 — Show all detectors in dropdown
7f66dbe — Fix cache key to include detector name
```

---

## Estado del proyecto

**Fase 3/4 — MVP Integration** ✅

- [x] Fase 1 — Frontend MVP con mock data
- [x] Fase 2 — Backend (FastAPI + yt-dlp + librosa)
- [x] Fase 3 — Integración frontend ↔ backend
- [ ] Fase 4 — Deploy

---

<sub>Hecho con leftover passion por [Piero Dev](https://github.com/pierodev)</sub>
