# SDD — StrumTube MVP

## Software Design Document

> **Proyecto:** StrumChord (StrumTube MVP)
> **Versión:** 1.1
> **Stack:** Nuxt 4 + FastAPI + librosa
> **Estado:** Fase 1 ✅ Frontend MVP | Fase 2 ✅ Backend Core | Fase 3 Pendiente
> **Autor:** Piero

---

## 1. Visión General

Aplicación web que permite pegar un link de YouTube, analizar el audio de la canción con un algoritmo de detección de acordes y mostrar los acordes sincronizados con el video.

### Concepto

```
[Pegar URL de YouTube] → [Descargar audio] → [Analizar con chroma + template matching]
    → [Devolver [{timestamp, chord}]] → [Mostrar acordes sincronizados con el video]
```

---

## 2. Stack Técnico

| Capa | Tecnología | Versión | Justificación |
|------|-----------|---------|---------------|
| Frontend | Nuxt 4 + Vue 3 | 4.4.8 | SSR, auto-imports, file-based routing, escalable |
| Estado | Pinia (via @pinia/nuxt) | 3.0 | Store oficial Vue, integración Nuxt nativa |
| Routing | File-based (Nuxt) | — | Auto-routing por pages/ |
| Estilos | Tailwind CSS (via @nuxtjs/tailwindcss) | 3.4 | Utilidades first, zero config con Nuxt |
| Backend | FastAPI | 0.138 | Async nativo, auto-docs, Python ideal para audio |
| ORM | SQLAlchemy | 2.0 | ORM maduro, async support |
| DB | SQLite | — | Sin dependencias externas, suficiente para MVP |
| Audio download | yt-dlp | 2026.6.9 | Descarga audio YouTube via Python |
| Audio analysis | librosa | 0.11.0 | Estándar en MIR (Music Information Retrieval) |
| Numéricas | numpy | 2.4 | Dependencia de librosa |
| Testing E2E | Playwright Agent CLI | 0.1.14 | Testing automatizado para coding agents |

### Dependencias del Sistema

| Herramienta | Versión | Propósito |
|------------|---------|-----------|
| Deno | 2.8.3 | JS runtime para yt-dlp (YouTube extraction) |
| FFmpeg | 8.1.1 | Conversión webm → wav para análisis |
| Python | 3.14.2 | Backend + servicios de audio |
| Node.js | 20+ | Frontend Nuxt |
| pnpm | 11.0.8 | Package manager |
| uv | 0.11.15 | Python package manager (alternativa a pip) |

---

## 3. Arquitectura

```
┌──────────────────────────────────────────────────────────┐
│                   Cliente (Browser) SSR/CSR               │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────────┐    │
│  │ Nuxt App  │  │ YouTube IFrame │  │ ChordDisplay     │   │
│  │ (4.4)    │  │ Player API    │  │ (sincronizado)   │   │
│  └────┬─────┘  └──────────────┘  └──────────────────┘    │
│       │                                                    │
│  ┌────▼──────────────┐                                     │
│  │    Pinia Store     │                                     │
│  │  (useMock: bool)   │                                     │
│  │                    │                                     │
│  │  ┌──── OR ────┐   │                                     │
│  │  │ mockData.js │   │   ← Fase 1 (sin backend)           │
│  │  └─────────────┘   │                                     │
│  │  ─ OR ─            │                                     │
│  │  │ api.js (fetch)  │   ← Fase 3 (con backend)           │
│  │  └────────────────┘│                                     │
│  └────┬───────────────┘                                     │
│       │ HTTP (proxy /api via Nitro devProxy)                 │
└───────┼───────────────────────────────────────────────────┘
        │
┌───────▼─────────────────────────────────────────────────┐
│                   FastAPI Server (Python)                │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────┐   │
│  │ Router   │  │ Service  │  │ services/             │   │
│  │ songs.py │──▶ layer    │──▶ ├─ youtube.py         │   │
│  │          │  │          │  │ ├─ audio.py           │   │
│  │ POST     │  │ analyze_ │  │ └─ chord_detector.py │   │
│  │ /analyze │  │ song()   │  │                      │   │
│  └──────────┘  └──────────┘  └──────────────────────┘   │
│                                    │                      │
│                               ┌────▼─────┐               │
│                               │ SQLite   │               │
│                               │ (cache)  │               │
│                               └──────────┘               │
└──────────────────────────────────────────────────────────┘
```

### Flujo de datos detallado

```
1. POST /analyze { "url": "https://youtube.com/watch?v=xxx" }
2. Validar URL (regex YouTube)
3. Verificar cache en SQLite (por video_id)
4. Si cache miss:
   a. yt-dlp obtiene metadata via --dump-json (title, duration, channel)
   b. yt-dlp descarga audio y convierte a WAV (--ffmpeg-location auto-detect)
      Requiere: deno (--js-runtime) + remote components (ejs:github)
   c. librosa carga el WAV a 22050Hz, mono
   d. Extraer chroma CQT (12 bins, hop_length=512)
   e. Aplicar template matching por ventana (~1s)
   f. Post-procesar: fusionar ventanas contiguas con mismo acorde
   g. Guardar resultado en SQLite
   h. Limpiar archivo temporal
5. Si cache hit: devolver resultado almacenado
6. Response: { video_id, title, duration, chords: [{ start, end, chord }] }
```

### Gotchas de yt-dlp (Windows)

| Problema | Solución |
|----------|----------|
| `--print` interfiere con descarga | Usar `--dump-json` para metadata en llamada separada |
| No encuentra ffmpeg en PATH | Pasar `--ffmpeg-location` con `shutil.which("ffmpeg")` |
| JS challenges sin resolver | Instalar deno + `--js-runtime deno --remote-components ejs:github` |

---

## 4. API Design

### `POST /api/analyze`

Analiza una canción de YouTube y devuelve los acordes.

**Request:**
```json
{
  "url": "https://www.youtube.com/watch?v=4-43lLKaqBQ"
}
```

**Response (200) — real (House of the Rising Sun, 249s):**
```json
{
  "video_id": "4-43lLKaqBQ",
  "title": "The Animals - House of the Rising Sun (1964)",
  "artist": "The Animals Tribute Channel (unofficial)",
  "duration": 249.0,
  "chords": [
    { "start": 0.05, "end": 1.23, "chord": "C" },
    { "start": 1.49, "end": 2.67, "chord": "D" },
    { "start": 2.93, "end": 4.09, "chord": "F" },
    { "start": 4.37, "end": 5.15, "chord": "A" },
    { "start": 5.15, "end": 5.53, "chord": "Am" },
    { "start": 5.78, "end": 6.94, "chord": "E" }
  ]
}
```

**Error (400):**
```json
{ "detail": "Invalid YouTube URL" }
```

**Error (422):**
```json
{ "detail": "Could not extract audio from this video" }
```

**Error (500):**
```json
{ "detail": "Internal processing error" }
```

### `GET /api/health`

```json
{ "status": "ok", "version": "1.0.0" }
```

---

## 5. Database Schema (SQLite)

```sql
CREATE TABLE songs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id    TEXT    NOT NULL UNIQUE,
    title       TEXT,
    artist      TEXT,
    duration    REAL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE chords (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    song_id   INTEGER NOT NULL REFERENCES songs(id),
    start     REAL    NOT NULL,  -- segundos
    end       REAL    NOT NULL,  -- segundos
    chord     TEXT    NOT NULL   -- ej: "Am", "C#m", "G7"
);

CREATE INDEX idx_songs_video_id ON songs(video_id);
CREATE INDEX idx_chords_song_id ON chords(song_id);
```

---

## 6. Frontend — Árbol de Componentes

```
app/app.vue (root)
 └── layouts/default.vue (header + <slot />)
      └── pages/index.vue
           ├── SearchBar.vue           ← input + botón submit
           ├── LoadingSpinner.vue      ← estado "procesando..."
           ├── ErrorMessage.vue        ← estado error
           ├── SongInfo.vue            ← título, artista, duración
           ├── ClientOnly
           │    └── VideoPlayer.vue    ← YouTube IFrame embed (CSR only)
           └── ChordDisplay.vue        ← lista de acordes sincronizados
                └── ChordItem.vue      ← acorde individual (start, end, nombre)

Composables (lógica compartida):
├── composables/useYouTube.ts     → carga API YT, createPlayer, polling
└── composables/useYTType.ts      → declaraciones de tipos YT
```

### Estados de cada componente

| Componente | Empty | Loading | Success | Error |
|-----------|-------|---------|---------|-------|
| SearchBar | Input vacío | Botón deshabilitado + spinner | Input habilitado | Input habilitado + mensaje error |
| VideoPlayer | Hidden | Skeleton | Video embed + play | Hidden + mensaje |
| ChordDisplay | Hidden | Skeleton (3-4 items) | Lista de acordes | Hidden |
| LoadingSpinner | Hidden | Mostrado | Hidden | Hidden |
| SongInfo | Hidden | Skeleton | Título/artista | Hidden |

### Pinia Store (`app/stores/song.ts`)

```ts
// Estado
{
  url: '',           // URL ingresada por el usuario
  status: 'idle',    // 'idle' | 'loading' | 'success' | 'error'
  videoId: '',
  title: '',
  artist: '',
  duration: 0,
  chords: [],
  error: null,
  currentTime: 0,    // tiempo actual del video (sincronizado)
  useMock: true      // Fase 1: true → mockData; Fase 3+: false → API real
}

// Acciones
- submitUrl(url)     // useMock ? mockData.fetch() : POST /api/analyze
- setCurrentTime(t)  // llamado por YouTube player callback
- reset()
```

### Sincronización con YouTube Player

```
YouTube IFrame Player API
  → onTimeUpdate callback (cada ~250ms)
  → Pinia store.setCurrentTime(currentTime)
  → ChordDisplay resalta el acorde activo:
      chords.find(c => c.start <= currentTime && c.end > currentTime)
```

---

## 7. Algoritmo de Detección de Acordes

### 7.1 Pipeline

```
Raw audio (WAV)
  → Resample a 22050Hz, mono
  → Calcular CQT (Constant-Q Transform)
  → Extraer chroma vector (12 bins: C C# D D# E F F# G G# A A# B)
  → Ventana de ~1 segundo (hop_length=512 @ 22050Hz ≈ 93 ventanas/segundo)
  → Por cada ventana:
      Comparar chroma contra templates de 24 acordes
      Elegir el acorde con mayor correlación coseno
  → Post-procesado:
      - Suavizado: mediana móvil de 3 frames sobre la clasificación
      - Merge: fusionar frames consecutivos con mismo acorde
      - Filtro: descartar acordes con duración < 0.3s (ruido)
      - Umbral de confianza: descartar score < 0.3 (silencio/ruido)
```

### 7.2 Templates de Acordes

24 templates (12 mayores + 12 menores):

```
Mayor: [1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0]  → C
Menor: [1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0]  → Cm
```

La correlación se calcula como **cosine similarity** entre el chroma vector normalizado y cada template normalizado. Se selecciona el template con mayor score (> 0.3).

### 7.3 Limitaciones conocidas (MVP)

| Limitación | Impacto | Mitigación futura |
|-----------|---------|-------------------|
| No detecta inversiones | Acorde correcto pero en distinta posición | Añadir templates de inversiones |
| Falsos positivos en secciones sin acordes | Acordes "fantasma" en solos de batería | Umbral de confianza mínima |
| Mono (no separa instrumentos) | Menor precisión en mezclas densas | Demucs para source separation |
| No detecta séptimas/novenas | Acordes ricos simplificados | Template extendido con séptimas |
| Transiciones rápidas poco precisas | Ventana fija de ~1s muy gruesa | Ventana adaptativa (0.5s-2s) |

---

## 8. Estructura del Proyecto

```
strumchord/
├── frontend/                       # Nuxt 4 project
│   ├── app/
│   │   ├── app.vue                 # Root: <NuxtLayout><NuxtPage />
│   │   ├── layouts/
│   │   │   └── default.vue         # Header + <slot />
│   │   ├── pages/
│   │   │   └── index.vue           # Página principal
│   │   ├── components/
│   │   │   ├── SearchBar.vue
│   │   │   ├── VideoPlayer.vue
│   │   │   ├── ChordDisplay.vue
│   │   │   ├── ChordItem.vue
│   │   │   ├── SongInfo.vue
│   │   │   ├── LoadingSpinner.vue
│   │   │   └── ErrorMessage.vue
│   │   ├── composables/
│   │   │   ├── useYouTube.ts       # YouTube IFrame API logic
│   │   │   └── useYTType.ts        # YT namespace types
│   │   ├── services/
│   │   │   ├── mockData.ts         # 3 canciones mock
│   │   │   └── api.ts              # API client (Fase 3+)
│   │   ├── stores/
│   │   │   └── song.ts             # Pinia store
│   │   └── assets/
│   │       └── css/
│   │           └── main.css        # Tailwind directives
│   ├── .playwright/
│   │   └── cli.config.json         # Playwright CLI config
│   ├── nuxt.config.ts
│   ├── package.json
│   └── tsconfig.json
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app + CORS
│   │   ├── config.py               # Settings via pydantic-settings
│   │   ├── database.py             # SQLite + SQLAlchemy engine
│   │   ├── models.py               # Song, Chord ORM models
│   │   ├── schemas.py              # Pydantic request/response
│   │   ├── routers/
│   │   │   └── songs.py            # POST /api/analyze, GET /api/health
│   │   └── services/
│   │       ├── youtube.py          # yt-dlp: metadata + audio download
│   │       ├── audio.py            # librosa loader
│   │       └── chord_detector.py   # Chroma CQT + template matching
│   ├── temp/                       # Audio temporal (gitignored)
│   ├── data/                       # SQLite DB (gitignored)
│   ├── .venv/                      # Virtualenv (gitignored)
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env
├── docs/
│   └── sdd.md                      # ← Este documento
├── docker-compose.yml
└── .gitignore
```

---

## 9. Plan de Implementación por Fases

### Fase 1: Frontend MVP con Mock Data ✅ COMPLETADA

**Objetivo:** Interfaz visual completa funcionando 100% con datos mock.

#### Lo que se construyó

| Archivo | Propósito |
|---------|-----------|
| `app/app.vue` | Root con `<NuxtLayout><NuxtPage />` |
| `app/layouts/default.vue` | Header con logo + título |
| `app/pages/index.vue` | Página principal con todos los componentes |
| `app/components/SearchBar.vue` | Input + botón Analyze con validación YouTube |
| `app/components/VideoPlayer.vue` | YouTube IFrame embed + polling sincronización |
| `app/components/ChordDisplay.vue` | Grid de acordes con highlight activo |
| `app/components/ChordItem.vue` | Card individual de acorde |
| `app/components/LoadingSpinner.vue` | Spinner animado |
| `app/components/ErrorMessage.vue` | Mensaje de error + botón reintentar |
| `app/components/SongInfo.vue` | Título, artista, duración |
| `app/composables/useYouTube.ts` | Lógica YouTube IFrame API (carga, player, polling) |
| `app/stores/song.ts` | Pinia store con useMock flag + estados |
| `app/services/mockData.ts` | 3 canciones mock con acordes hardcodeados |
| `app/services/api.ts` | API client stub (para Fase 3) |
| `nuxt.config.ts` | Config con módulos + devProxy |

#### Detalles de implementación

- **Migración de Vite a Nuxt 4**: Se reemplazó el scaffold inicial de Vite por Nuxt 4 con estructura `app/`. Componentes auto-importados por filename.
- **Templates mock**: 3 canciones — *In the End* (26 acordes, 216s), *Sweet Child O' Mine* (23 acordes, 356s), *Smoke on the Water* (25 acordes, 300s). Timestamps detallados por acorde.
- **YouTube sincronización**: Polling cada 200ms del `player.getCurrentTime()` → store → `ChordDisplay` resalta acorde activo.
- **`<ClientOnly>`**: Necesario porque YouTube IFrame API solo corre en browser (no SSR).
- **Estados**: idle, loading, success, error — cada componente reacciona según su estado.

#### Criterios de aceptación ✅
- [x] Input de URL + botón "Analyze" funcional
- [x] Validación local de formato YouTube (regex)
- [x] Estado loading con spinner por 2-4s simulado
- [x] Error mostrado si URL inválida
- [x] 3 canciones mock funcionan con datos diferentes
- [x] Video embed con YouTube IFrame API carga correctamente
- [x] Acordes sincronizados con el tiempo del video
- [x] Acorde activo resaltado visualmente
- [x] Layout responsive (mobile + desktop)
- [x] Build exitoso (`pnpm run build`)

---

### Fase 2: Backend Core ✅ COMPLETADA

**Objetivo:** API real que recibe URL de YouTube y devuelve acordes.

#### Lo que se construyó

| Archivo | Propósito |
|---------|-----------|
| `app/main.py` | FastAPI app con CORS |
| `app/config.py` | Config vía pydantic-settings + `.env` |
| `app/database.py` | SQLite engine + session + init |
| `app/models.py` | Song, Chord (SQLAlchemy) |
| `app/schemas.py` | AnalyzeRequest, AnalyzeResponse, ChordSchema |
| `app/routers/songs.py` | POST /api/analyze, GET /api/health |
| `app/services/youtube.py` | yt-dlp: metadata (--dump-json) + audio download |
| `app/services/audio.py` | librosa.load() + cleanup |
| `app/services/chord_detector.py` | Chroma CQT + 24 templates + post-procesado |

#### Gotchas encontrados y resueltos

1. **yt-dlp + --print**: El flag `--print` interfiere con la descarga real del audio. Solución: usar `--dump-json` para metadata en una llamada separada, y otra llamada para descargar.

2. **JS runtime**: YouTube requiere JS challenges. Instalar **Deno** y pasar `--js-runtime deno --remote-components ejs:github`.

3. **FFmpeg**: yt-dlp no encuentra ffmpeg aunque esté en PATH del shell. Solución: detectar con `shutil.which("ffmpeg")` y pasar `--ffmpeg-location`.

4. **librosa warning**: `PySoundFile failed. Trying audioread instead` — es un warning conocido en Windows. No afecta funcionalidad.

#### Endpoints verificados

| Endpoint | Estado | Tiempo |
|----------|--------|--------|
| `GET /api/health` | ✅ `{"status":"ok"}` | instant |
| `POST /api/analyze` (URL válida) | ✅ 200 + chords array | ~60s (first) |
| `POST /api/analyze` (cache hit) | ✅ 200 desde SQLite | ~2s |
| `POST /api/analyze` (URL inválida) | ✅ 400 | instant |
| `POST /api/analyze` (sin audio) | ✅ 422 | dependiente |

#### Canción de prueba

- **House of the Rising Sun** — The Animals (249s, YouTube `4-43lLKaqBQ`)
- ~160 acordes detectados (Am, C, D, F, E, Em, Dm, A, A#)
- Cache: primer request ~60s (download + process), segundo request ~2s (SQLite)

#### Criterios de aceptación ✅
- [x] `POST /api/analyze` con URL válida devuelve 200 + chords array
- [x] `POST /api/analyze` con URL inválida devuelve 400
- [x] Mismo video dos veces → segunda vez desde cache
- [x] Errores de yt-dlp/librosa capturados como 422/500
- [x] `GET /api/health` devuelve 200
- [x] Audio temporal se elimina después de procesar

---

### Fase 3: Integración Frontend + Backend (Pendiente)

**Objetivo:** Conectar frontend real con backend. Reemplazar mock data por API real.

#### Tareas

1. **Switch Mock → Real**
   - `stores/song.ts`: cambiar `useMock=false` por defecto
   - `services/api.ts`: apuntar a `/api/analyze` (proxy vía Nitro)
   - Probar flujo end-to-end

2. **CORS**
   - Backend ya tiene CORS configurado para `localhost:3000,3001,5173`
   - Proxy vía `nuxt.config.ts` → `devProxy: { "/api": { target: "http://localhost:8000" } }`

3. **Docker**
   - `Dockerfile` para backend
   - `docker-compose.yml` con backend + frontend

4. **UX Refinements**
   - Mensaje real de progreso durante análisis (~60s)
   - Botón "Try again" en estado error
   - Keyboard shortcut: Enter para submit

5. **Manejo de bordes**
   - Videos sin audio disponible
   - Videos muy largos (> 15 min)
   - Cancelar request anterior si cambia de URL

#### Criterios de aceptación
- [ ] Frontend + backend funcionando juntos localmente
- [ ] Mock data se reemplaza por datos reales de la API
- [ ] Loading state muestra progreso real
- [ ] Errores del backend se muestran correctamente en UI
- [ ] Docker compose levanta todo con un comando

---

### Fase 4: Deploy (Pendiente)

**Objetivo:** Poner en producción.

| Componente | Opción MVP | Alternativa |
|-----------|-----------|-------------|
| Frontend | Vercel (gratis, zero-config) | Netlify |
| Backend | Railway / Render | Fly.io, DigitalOcean |
| DB | SQLite (incluida) | PostgreSQL (cuando escale) |
| Almacén audio | Temp files en disco | S3 (cuando escale) |

#### Tareas
1. Configurar build de frontend (`pnpm run build`)
2. Configurar Vercel para frontend
3. Configurar Railway/Render para backend
4. Variables de entorno en producción
5. Probar flujo completo en producción

---

## 10. Testing con Playwright Agent CLI ✅ CONFIGURADO

### Instalación

```bash
npm install -g @playwright/cli@latest
playwright-cli install-browser        # descarga Chromium + Firefox + WebKit
playwright-cli install --skills       # instala skills para el agente
```

### Configuración (`.playwright/cli.config.json`)

```json
{
  "browser": {
    "browserName": "chromium",
    "contextOptions": { "viewport": { "width": 1280, "height": 720 } },
    "launchOptions": { "headless": true }
  },
  "snapshot": { "mode": "full" },
  "outputDir": "./.playwright/output",
  "timeouts": { "action": 5000, "navigation": 30000 }
}
```

### Comandos útiles

```bash
# Abrir la app
playwright-cli open http://localhost:3000

# Escribir en el input
playwright-cli fill <ref> "https://youtube.com/watch?v=..."

# Click botón
playwright-cli click <ref>

# Esperar y tomar snapshot
playwright-cli snapshot

# Ver consola del navegador
playwright-cli console
```

### Flujo de test verificado (con Playwright CLI)

```
playwright-cli open http://localhost:3001
→ App carga, muestra input + texto idle

playwright-cli fill e14 "https://www.youtube.com/watch?v=eVTXPUF4Oz4"
→ Input se llena con la URL

playwright-cli click e15
→ Botón cambia a "Analyzing…" + spinner aparece

playwright-cli snapshot (esperar ~3-5s mock)
→ Muestra: título "In the End", artista "Linkin Park",
   duración "3:36", 26 acordes con timestamps
```

### Notas
- Skills instalados en `.claude/skills/playwright-cli`
- Output de snapshots en `.playwright/output/` (gitignored)
- Usar `-s=<session>` para sesiones aisladas

---

## 11. Manejo de Errores

### Backend

| Error | HTTP Status | Causa |
|-------|------------|-------|
| Invalid URL | 400 | URL no es de YouTube |
| Video too long | 400 | Duración > 15 min |
| Audio extraction | 422 | yt-dlp falla (sin audio, región bloqueada) |
| Audio loading | 422 | librosa no puede cargar el WAV |
| Processing | 500 | Error inesperado en chord_detector |
| Timeout | 504 | Análisis tomó > 120s |

### Frontend

| Estado | Acción |
|--------|--------|
| `status === 'error'` | Mostrar `ErrorMessage` con mensaje del backend |
| URL vacía | Deshabilitar botón |
| URL inválida | Mostrar error local sin llamar API |
| Processing > 10s | Mostrar mensaje "Analyzing song…" |
| Network error | Mostrar "Could not connect to server" |

---

## 12. Variables de Entorno

### Backend (`.env`)

```env
APP_NAME=strumchord
APP_VERSION=1.0.0
DEBUG=true
HOST=0.0.0.0
PORT=8000
MAX_DURATION_SECONDS=900
PROCESSING_TIMEOUT_SECONDS=120
CORS_ORIGINS=http://localhost:3000,http://localhost:3001
```

---

## 13. Rendimiento y Limitaciones

### Tiempos reales medidos (House of the Rising Sun, 249s, ~47MB WAV)

| Operación | Tiempo | Observación |
|-----------|--------|-------------|
| yt-dlp metadata (--dump-json) | ~5s | Conexión + JS challenge solving |
| yt-dlp download + WAV convert | ~30s | WebM 3.58MiB + ffmpeg conversion |
| librosa load + CQT + chroma | ~15s | Archivo WAV 47MB |
| Template matching | ~2s | 24 templates × ~19K frames |
| **Total (first request)** | **~60s** | Sin cache |
| **Cache hit (SQLite)** | **~2s** | Solo query + response |

### Cache

- Una vez analizada, la canción se guarda en SQLite
- Requests subsecuentes: response en ~2s
- Cache permanente (sin TTL en MVP)

### Limitaciones MVP

- Sin autenticación
- Sin cola de procesamiento (síncrono, ~60s de espera)
- Sin separación de fuentes (mono mix)
- Sin detección de séptimas/novenas/inversiones
- Sin rate limiting
- Sin tests automatizados (solo manual vía Playwright CLI)

---

## 14. Dependencias

### Backend (`requirements.txt`)

```
fastapi>=0.111.0
uvicorn[standard]>=0.30.0
yt-dlp>=2024.12.0
librosa>=0.10.0
numpy>=1.26.0
SQLAlchemy>=2.0.0
pydantic>=2.5.0
pydantic-settings>=2.1.0
aiofiles>=24.0.0
```

### Frontend (`package.json`)

| Paquete | Versión | Propósito |
|---------|---------|-----------|
| `nuxt` | ^4.4.8 | Framework (incluye Vue 3, Vite, Vue Router) |
| `@pinia/nuxt` | ^0.11.3 | Pinia module para Nuxt |
| `pinia` | ^3.0.4 | Estado global |
| `@nuxtjs/tailwindcss` | ^6.14.0 | Tailwind CSS zero-config |

### Globales (herramientas del sistema)

| Herramienta | Instalación | Propósito |
|------------|-------------|-----------|
| `@playwright/cli` | `npm install -g` | Testing E2E automatizado |
| Deno | `winget install DenoLand.Deno` | JS runtime para yt-dlp |
| FFmpeg | `winget install Gyan.FFmpeg` | Conversión audio webm → wav |
| Python | — | Backend FastAPI |
| uv | — | Python package manager |
