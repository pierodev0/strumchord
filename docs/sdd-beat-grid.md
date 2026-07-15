# SDD — Beat-Aligned Grid con Time Signature Detection

## Software Design Document

> **Proyecto:** StrumChord
> **Feature:** Beat-Aligned Chord Grid + Automatic Time Signature Detection
> **Versión SDD:** 1.0
> **Dependencias:** Fase A (Strategy Pattern) ✅ — este SDD asume que los detectores de acordes ya están refactorizados
> **Estado:** Planificación

---

## 1. Visión General

### Concepto

Actualmente StrumChord muestra acordes como una lista plana o timeline horizontal proporcional al tiempo. El salto cualitativo es **organizar los acordes en una grilla rítmica alineada a los beats de la canción**, agrupada en compases según el time signature detectado automáticamente.

```
HOY:  |------C------|---G---|--Am--|--------F--------|  ← escala lineal de tiempo
                                                          (sin información rítmica)

MAÑANA:  4/4
         |  C  |  C  |  G  |  G  |  ← un beat por celda
         |  Am |  F  |  C  |  G  |
         beat1 beat2 beat3 beat4    ← compás de 4 beats
```

### ¿Por qué es importante?

| Problema actual | Solución con beat grid |
|----------------|----------------------|
| Acordes con duración irregular difíciles de leer a simple vista | Cada beat es una celda del mismo tamaño → patrón rítmico visible al instante |
| No sabés cuándo cambiar de acorde rítmicamente | Acorde alineado al beat exacto → sabés en qué beat del compás cambiar |
| Canciones en 3/4 o 6/8 se ven igual que 4/4 | Time signature detectado → grilla adaptativa |
| Difícil seguir la estructura de la canción (estrofa/coro) | Compases numerados → navegación por estructura |

### User Stories

- Como músico, quiero ver los acordes alineados a los beats para saber el ritmo exacto de cada cambio.
- Como principiante, quiero ver el time signature para entender si la canción es 4/4, 3/4 o 6/8.
- Como usuario avanzado, quiero cambiar entre timeline horizontal y beat grid según prefiera.
- Como estudiante, quiero que el beat grid haga scroll automático sincronizado con el video.

---

## 2. Stack & Dependencias

### Backend

| Paquete | Versión | Propósito | ¿Nuevo? |
|---------|---------|-----------|---------|
| `librosa` | >=0.10.0 | `librosa.beat.beat_track` para BPM + beats base | Ya instalado |
| `madmom` | 0.16.1+ | `RNNBeatProcessor + DBNBeatTrackingProcessor` para beats + downbeats reales | **Nuevo (opcional)** |
| `numpy` | >=1.26.0 | Procesamiento de arrays | Ya instalado |

### Frontend

| Paquete | Propósito | ¿Nuevo? |
|---------|-----------|---------|
| Nuxt 4 + Vue 3 | Framework | Ya instalado |
| Pinia | Store | Ya instalado |
| Tailwind CSS | Estilos | Ya instalado |

No se requieren nuevas dependencias de frontend. Toda la lógica del beat grid es CSS Grid + Vue reactivity.

---

## 3. Arquitectura

```
┌──────────────────────────────────────────────────────────────────────┐
│                          Frontend (Nuxt 4)                            │
│                                                                       │
│  ┌──────────────┐   ┌───────────────────┐   ┌────────────────────┐   │
│  │ ChordDisplay  │   │   BeatGrid.vue    │   │   VideoPlayer      │   │
│  │ (horizontal/  │   │ (measure grid con │   │   (YouTube IFrame) │   │
│  │  vertical)    │   │  time signature)  │   │                    │   │
│  └──────────────┘   └────────┬──────────┘   └─────────┬──────────┘   │
│                              │                         │              │
│  ┌───────────────────────────▼─────────────────────────▼──────────┐   │
│  │                     Pinia Store (song.ts)                        │   │
│  │  chords: Chord[], beats: number[], downbeats: number[],         │   │
│  │  bpm: number, timeSignature: string, viewMode: ViewMode         │   │
│  └───────────────────────────┬─────────────────────────────────────┘   │
│                              │                                         │
│  ┌───────────────────────────▼─────────────────────────────────────┐   │
│  │                    API Client (api.ts)                            │   │
│  │  analyzeSong(url) → {chords, ...}                                │   │
│  │  analyzeBeats(url) → {beats, downbeats, bpm, timeSignature}     │   │
│  └───────────────────────────┬─────────────────────────────────────┘   │
└──────────────────────────────┼─────────────────────────────────────────┘
                               │ HTTP (proxy /api via Nitro devProxy)
┌──────────────────────────────┼─────────────────────────────────────────┐
│                    Backend (FastAPI)                                    │
│                              │                                         │
│  ┌───────────────────────────▼─────────────────────────────────────┐   │
│  │                    Router (songs.py)                              │   │
│  │  POST /api/analyze       → chords (existente)                   │   │
│  │  POST /api/analyze/beats → beats + time signature  ★ NUEVO ★  │   │
│  │  GET  /api/detectors     → available detectors (existente)      │   │
│  │  GET  /api/health        → health (existente)                   │   │
│  └───────────────────────────┬─────────────────────────────────────┘   │
│                              │                                         │
│  ┌───────────────────────────▼─────────────────────────────────────┐   │
│  │                  Service Layer                                    │   │
│  │                                                                   │   │
│  │  ┌─────────────────────┐  ┌──────────────────────────────┐       │   │
│  │  │ chord_detection/     │  │  beat_detection/  ★ NUEVO ★ │       │   │
│  │  │ ├─ base.py           │  │  ├─ base.py                 │       │   │
│  │  │ ├─ librosa_detector  │  │  ├─ librosa_beat.py         │       │   │
│  │  │ ├─ chordino_detector │  │  ├─ madmom_beat.py (opt)    │       │   │
│  │  │ └─ factory.py        │  │  └─ factory.py              │       │   │
│  │  └─────────────────────┘  └──────────────────────────────┘       │   │
│  │                              │                                      │
│  │  ┌───────────────────────────▼──────────────────────────────────┐  │
│  │  │                  Services utilitarios                         │  │
│  │  │  youtube.py → yt-dlp: metadata + audio download              │  │
│  │  │  audio.py   → librosa.load() + cleanup                       │  │
│  │  └──────────────────────────────────────────────────────────────┘  │
│  └────────────────────────────────────────────────────────────────────┘  │
│                              │                                         │
│  ┌───────────────────────────▼─────────────────────────────────────┐   │
│  │                    SQLite (cache)                                 │   │
│  │  songs, chords (existentes)                                      │   │
│  │  beats + downbeats + bpm + time_sig (nuevos campos en Song)     │   │
│  └───────────────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────────────┘
```

### Principios de diseño

1. **Separación de concerns**: Beat detection es independiente de chord detection. Se pueden llamar por separado o combinados.
2. **Strategy Pattern** (mismo approach que chord detection): `BeatDetectorStrategy` con implementaciones intercambiables.
3. **Cache agresivo**: Beats se cachean en SQLite igual que chords (mismo `video_id` + `detector`).
4. **Degradación elegante**: Si madmom no está instalado, librosa da beats básicos. Si librosa falla, el frontend cae a timeline normal.

---

## 4. Backend — Diseño Detallado

### 4.1 Beat Detection — Strategy Pattern

#### `backend/app/services/beat_detection/base.py`

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class BeatTrack:
    beats: list[float]          # tiempos en segundos de cada beat
    downbeats: list[float]      # tiempos en segundos del primer beat de cada compás
    bpm: float                  # beats por minuto (redondeado a 1 decimal)
    time_signature: str         # ej: "4/4", "3/4", "6/8"


class BeatDetectorStrategy(ABC):

    @abstractmethod
    def detect(self, audio_input, sr: int | None = None) -> BeatTrack:
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @property
    def capabilities(self) -> list[str]:
        return ["bpm", "beats"]
```

#### 4.1.1 `LibrosaBeatDetector` — Backend principal (siempre disponible)

Algoritmo:

```
1. Cargar audio con librosa.load (y, sr)
2. Calcular onset envelope con librosa.onset.onset_strength
3. Estimar tempo y beats con librosa.beat.beat_track:
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr, units='frames')
4. Convertir frames a tiempo: beat_times = librosa.frames_to_time(beat_frames, sr=sr)
5. Downbeats heurísticos:
    - Si tempo > 120: asumir 4/4 → downbeats cada 4 beats
    - Sino: analizar patrón de onset strength local maxima → elegir metro
6. Time signature:
    - Intentar inferir con autocorrelación de intervalos entre beats
    - Si falla: default "4/4"
7. Devolver BeatTrack
```

```python
class LibrosaBeatDetector(BeatDetectorStrategy):
    name = "librosa"

    @property
    def capabilities(self) -> list[str]:
        return ["bpm", "beats"]

    def detect(self, audio_input, sr: int | None = None) -> BeatTrack:
        import librosa

        if isinstance(audio_input, tuple):
            y, sr = audio_input
        else:
            y, sr = librosa.load(audio_input, sr=sr or 22050)

        tempo, beat_frames = librosa.beat.beat_track(
            y=y, sr=sr,
            units='frames',
            trim=True,
        )
        beat_times = librosa.frames_to_time(beat_frames, sr=sr).tolist()

        if len(beat_times) < 2:
            return BeatTrack(
                beats=[],
                downbeats=[],
                bpm=float(round(tempo, 1)),
                time_signature="4/4",
            )

        # Inferir time signature del patrón de intervalos
        intervals = np.diff(beat_times)
        mean_interval = np.mean(intervals)

        # Agrupar beats en compases según el patrón más común
        # Si los intervalos son consistentes, asumir 4/4
        # Si hay un patrón 3 fuerte, asumir 3/4
        ts, beats_per_bar = self._infer_time_signature(y, sr, beat_times, tempo)

        downbeats = beat_times[::beats_per_bar]

        return BeatTrack(
            beats=beat_times,
            downbeats=downbeats.tolist(),
            bpm=float(round(tempo, 1)),
            time_signature=ts,
        )

    def _infer_time_signature(self, y, sr, beat_times, tempo):
        """
        Inferir time signature analizando la estructura rítmica.
        """
        # Calcular onset strength envelope
        onset_env = librosa.onset.onset_strength(y=y, sr=sr)

        # Detectar acentos en cada beat
        beat_frames = librosa.time_to_frames(beat_times, sr=sr).astype(int)
        beat_frames = np.clip(beat_frames, 0, len(onset_env) - 1)
        onset_at_beats = onset_env[beat_frames]

        if len(onset_at_beats) < 4:
            return "4/4", 4

        # Calcular autocorrelación para encontrar el metro
        # Probar metros: 2, 3, 4, 6 beats por compás
        candidates = {2: "2/4", 3: "3/4", 4: "4/4", 6: "6/8"}
        best_score = -1
        best_bar_size = 4

        for bar_size, ts in candidates.items():
            if len(onset_at_beats) < bar_size * 2:
                continue
            # Puntaje: qué tan fuerte es el downbeat en cada grupo
            n_groups = len(onset_at_beats) // bar_size
            groups = onset_at_beats[:n_groups * bar_size].reshape(-1, bar_size)
            # El downbeat (primer beat) debería ser más fuerte
            downbeats_strength = groups[:, 0].mean()
            other_strength = groups[:, 1:].mean()
            if other_strength > 0:
                score = downbeats_strength / other_strength
            else:
                score = 0
            if score > best_score:
                best_score = score
                best_bar_size = bar_size

        ts = candidates.get(best_bar_size, "4/4")
        return ts, best_bar_size
```

#### 4.1.2 `MadmomBeatDetector` — Backend opcional (alta precisión)

Algoritmo (tomado de ChordMiniApp):

```
1. Cargar audio con madmom.audio.signal.Signal(audio_path, sample_rate=44100)
2. Procesar con RNNBeatProcessor → red neuronal recurrente entrenada en beats
3. Aplicar DBNBeatTrackingProcessor → Dynamic Bayesian Network para tracking
   - Parámetros: min_bpm=55, max_bpm=215, fps=100
   - Esto produce beat_times + downbeats simultáneamente
4. Separar beats en downbeats (primer beat de cada compás)
5. Calcular BPM desde intervalos medios entre beats
6. Detectar time signature:
   - Downbeats cada N beats → N = beats_per_bar
   - Mapear: 2→"2/4", 3→"3/4", 4→"4/4", 6→"6/8"
```

```python
class MadmomBeatDetector(BeatDetectorStrategy):
    name = "madmom"

    @property
    def available(self) -> bool:
        try:
            import madmom  # noqa: F401
            return True
        except ImportError:
            return False

    @property
    def capabilities(self) -> list[str]:
        return ["bpm", "beats", "downbeats", "time_signature"]

    def detect(self, audio_input, sr: int | None = None) -> BeatTrack:
        from madmom.features.beats import (
            RNNBeatProcessor,
            DBNBeatTrackingProcessor,
        )
        from madmom.features.downbeats import (
            RNNDownBeatProcessor,
            DBNDownBeatTrackingProcessor,
        )

        if isinstance(audio_input, tuple):
            # madmom trabaja con path de archivo
            raise TypeError("MadmomBeatDetector requires audio path, not (y, sr) tuple")

        # Procesar beats con RNN + DBN
        proc = DBNBeatTrackingProcessor(
            min_bpm=55,
            max_bpm=215,
            fps=100,
        )
        act = RNNBeatProcessor()(audio_input)
        beat_times = proc(act).tolist()

        # Procesar downbeats (también detecta tipo de beat: 1, 2, 3, ...)
        downbeat_proc = DBNDownBeatTrackingProcessor(
            min_bpm=55,
            max_bpm=215,
            fps=100,
            num_beats_per_bar=[2, 3, 4],
        )
        downbeat_act = RNNDownBeatProcessor()(audio_input)
        downbeat_result = downbeat_proc(downbeat_act)  # [[time, beat_number], ...]

        downbeats = [row[0] for row in downbeat_result if row[1] == 1.0]
        unique_beats = set(int(row[1]) for row in downbeat_result if row[1] > 0)
        beats_per_bar = max(unique_beats) if unique_beats else 4

        ts_map = {2: "2/4", 3: "3/4", 4: "4/4", 6: "6/8"}
        ts = ts_map.get(beats_per_bar, "4/4")

        # BPM desde intervalos de beat
        if len(beat_times) >= 2:
            intervals = np.diff(beat_times)
            bpm = float(np.round(60.0 / np.mean(intervals), 1))
        else:
            bpm = 120.0  # default

        return BeatTrack(
            beats=beat_times,
            downbeats=downbeats if downbeats else beat_times[::beats_per_bar],
            bpm=bpm,
            time_signature=ts,
        )
```

### 4.2 Factory Pattern

#### `backend/app/services/beat_detection/factory.py`

```python
class BeatDetectorFactory:
    _detectors: dict[str, type[BeatDetectorStrategy]] = {}

    @classmethod
    def register(cls, name: str, detector_cls: type[BeatDetectorStrategy]) -> None:
        cls._detectors[name] = detector_cls

    @classmethod
    def create(cls, detector_type: str) -> BeatDetectorStrategy:
        if detector_type not in cls._detectors:
            available = list(cls._detectors.keys())
            raise ValueError(f"Unknown beat detector '{detector_type}'. Available: {available}")
        return cls._detectors[detector_type]()

    @classmethod
    def detector_info_list(cls) -> list[dict]:
        result = []
        for name, detector_cls in cls._detectors.items():
            try:
                instance = detector_cls()
                available = getattr(instance, "available", True)
                caps = instance.capabilities
            except Exception:
                available = False
                caps = []
            result.append({"name": name, "available": available, "capabilities": caps})
        return result


BeatDetectorFactory.register("librosa", LibrosaBeatDetector)

try:
    from app.services.beat_detection.madmom_beat import MadmomBeatDetector
    BeatDetectorFactory.register("madmom", MadmomBeatDetector)
except ImportError:
    pass
```

### 4.3 Nuevos Schemas

En `backend/app/schemas.py`:

```python
class AnalyzeBeatsRequest(BaseModel):
    url: str
    beat_detector: str = "librosa"


class AnalyzeBeatsResponse(BaseModel):
    video_id: str
    title: str
    artist: str
    duration: float
    beat_detector: str
    beats: list[float]          # tiempos en segundos de cada beat
    downbeats: list[float]      # tiempos del primer beat de cada compás
    bpm: float                  # beats por minuto
    time_signature: str         # ej: "4/4", "3/4", "6/8"
    beats_count: int            # total de beats detectados
    measures_count: int         # total de compases (floor(beats / beats_per_bar))
```

### 4.4 Modelo de Datos — SQLite Cache

En `backend/app/models.py` — extender `Song` con campos de beat:

```python
class Song(Base):
    __tablename__ = "songs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    video_id = Column(String, nullable=False)
    detector = Column(String, nullable=False, default="librosa")
    title = Column(String, nullable=True)
    artist = Column(String, nullable=True)
    duration = Column(Float, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    # Beat detection cache  ★ NUEVO ★
    bpm = Column(Float, nullable=True)
    time_signature = Column(String, nullable=True)
    beats_json = Column(String, nullable=True)       # JSON array de floats
    downbeats_json = Column(String, nullable=True)   # JSON array de floats
    beat_detector = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint("video_id", "detector", name="uq_song_video_detector"),
    )
```

**Nota**: Se almacenan beats como JSON string (SQLite no tiene arrays nativos). Esto es simple y eficiente para datos que siempre se leen/escriben completos.

Alternativa: tabla separada `Beat` (similar a `Chord`) para consultas flexibles. Pero beats se usan siempre completos, nunca por rango, así que JSON column es más performante.

### 4.5 Nueva Ruta API

En `backend/app/routers/songs.py`:

```python
@router.post("/analyze/beats", response_model=AnalyzeBeatsResponse)
def analyze_beats(req: AnalyzeBeatsRequest, db: Session = Depends(get_session)):
    video_id = extract_video_id(req.url)
    if not video_id:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")

    # Buscar en cache (misma canción + mismo beat_detector)
    existing = db.query(Song).filter(
        Song.video_id == video_id,
        Song.beat_detector == req.beat_detector,
    ).first()
    if existing and existing.beats_json:
        return AnalyzeBeatsResponse(
            video_id=existing.video_id,
            title=existing.title or "",
            artist=existing.artist or "",
            duration=existing.duration or 0.0,
            beat_detector=req.beat_detector,
            beats=json.loads(existing.beats_json),
            downbeats=json.loads(existing.downbeats_json) if existing.downbeats_json else [],
            bpm=existing.bpm or 0.0,
            time_signature=existing.time_signature or "4/4",
            beats_count=len(json.loads(existing.beats_json)),
            measures_count=len(json.loads(existing.downbeats_json)) if existing.downbeats_json else 0,
        )

    # Cache miss → procesar audio
    try:
        info = extract_audio(req.url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to extract audio: {str(e)}")

    try:
        detector = BeatDetectorFactory.create(req.beat_detector)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if hasattr(detector, "available") and not detector.available:
        raise HTTPException(
            status_code=400,
            detail=f"Beat detector '{req.beat_detector}' is not available on this system.",
        )

    try:
        y, sr = load_audio(info["audio_path"])
        track = detector.detect((y, sr))
    except Exception as e:
        traceback.print_exc()
        cleanup(info["audio_path"])
        raise HTTPException(status_code=500, detail=f"Beat detection failed: {str(e)}")

    cleanup(info["audio_path"])

    # Guardar en cache
    song = Song(
        video_id=info["video_id"],
        detector="librosa",  # detector de acordes default
        beat_detector=req.beat_detector,
        title=info["title"],
        artist=info["artist"],
        duration=info["duration"],
        beats_json=json.dumps(track.beats),
        downbeats_json=json.dumps(track.downbeats),
        bpm=track.bpm,
        time_signature=track.time_signature,
    )
    db.add(song)
    db.commit()

    return AnalyzeBeatsResponse(
        video_id=info["video_id"],
        title=info["title"],
        artist=info["artist"],
        duration=info["duration"],
        beat_detector=req.beat_detector,
        beats=track.beats,
        downbeats=track.downbeats,
        bpm=track.bpm,
        time_signature=track.time_signature,
        beats_count=len(track.beats),
        measures_count=len(track.downbeats),
    )
```

### 4.6 Endpoint Consolidado (Futuro)

Para el MVP de beat grid se puede mantener la estrategia de dos llamadas separadas:
1. `POST /api/analyze` → chords
2. `POST /api/analyze/beats` → beats

Pero una optimización futura es agregar un endpoint único:

```
POST /api/analyze/full
→ { chords: [...], beats: {...} }
```

Que ejecuta ambos detectores en paralelo (threading) y devuelve todo en una response.

---

## 5. Frontend — Diseño Detallado

### 5.1 Nuevos Tipos

En `frontend/app/services/mockData.ts`:

```typescript
export interface BeatResult {
  videoId: string
  title: string
  artist: string
  duration: number
  beatDetector: string
  beats: number[]
  downbeats: number[]
  bpm: number
  timeSignature: string
  beatsCount: number
  measuresCount: number
}
```

### 5.2 Store — Nuevo Estado

En `frontend/app/stores/song.ts` — agregar:

```typescript
// --- Nuevos campos de beat ---
const beatResult = ref<BeatResult | null>(null)
const beats = ref<number[]>([])
const downbeats = ref<number[]>([])
const bpm = ref(0)
const timeSignature = ref('4/4')
const viewMode = ref<'horizontal' | 'vertical' | 'beatgrid'>('horizontal')

// --- Nueva acción ---
async function analyzeBeats(inputUrl: string) {
  // Solo si no está en mock mode
  if (useMock.value) {
    // Generar beats sintéticos desde los chords
    generateMockBeats(inputUrl)
    return
  }
  const { analyzeSongBeats } = await import('~/services/api')
  try {
    const result = await analyzeSongBeats(inputUrl, detector.value === 'madmom' ? 'madmom' : 'librosa')
    beats.value = result.beats
    downbeats.value = result.downbeats
    bpm.value = result.bpm
    timeSignature.value = result.timeSignature
    beatResult.value = result
  } catch {
    // Degradación elegante: si falla beat detection, queda vacío
    console.warn('Beat detection failed, falling back to timeline')
  }
}
```

### 5.3 Mock Data — Beats Sintéticos

Para mantener la experiencia offline, generar beats sintéticos desde los chords existentes:

```typescript
function generateMockBeats(url: string) {
  const song = mockSongs[url]
  if (!song) return

  // Inferir BPM desde duración y cantidad de cambios de acorde
  const avgChordDuration = song.duration / song.chords.length
  const estimatedBpm = Math.round(60 / avgChordDuration * 4)

  // Generar beats regulares
  const beatInterval = 60 / estimatedBpm
  const beatCount = Math.floor(song.duration / beatInterval)
  const beats: number[] = []
  for (let i = 0; i < beatCount; i++) {
    beats.push(i * beatInterval)
  }

  // Downbeats cada 4 beats (asumir 4/4)
  const downbeats = beats.filter((_, i) => i % 4 === 0)

  bpm.value = estimatedBpm
  timeSignature.value = '4/4'
  beats.value = beats
  downbeats.value = downbeats
}
```

Este llamado se integra en `submitUrl()` para que se dispare automáticamente después de obtener los chords.

### 5.4 API Client

En `frontend/app/services/api.ts`:

```typescript
export async function analyzeSongBeats(url: string, beatDetector?: string): Promise<BeatResult> {
  const res = await fetch('/api/analyze/beats', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, beat_detector: beatDetector ?? 'librosa' }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Error del servidor' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  const data = await res.json()
  return {
    videoId: data.video_id,
    title: data.title,
    artist: data.artist,
    duration: data.duration,
    beatDetector: data.beat_detector,
    beats: data.beats,
    downbeats: data.downbeats,
    bpm: data.bpm,
    timeSignature: data.time_signature,
    beatsCount: data.beats_count,
    measuresCount: data.measures_count,
  }
}
```

### 5.5 BeatGrid.vue — Componente Principal

#### Propósito

Renderizar una grilla de acordes donde cada celda representa un beat, agrupada en compases según el time signature detectado.

#### Estructura del Template

```
┌────────────────────────────────────────────────────────────┐
│  4/4  ♩ = 120                   [combo view mode] [detector] │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  ┌─────────┬─────────┬─────────┬─────────┐    Compás 1    │
│  │   C     │   C     │   G     │   G     │                │
│  │  beat 1  │  beat 2  │  beat 3  │  beat 4  │                │
│  └─────────┴─────────┴─────────┴─────────┘    ← bar line  │
│                                                            │
│  ┌─────────┬─────────┬─────────┬─────────┐    Compás 2    │
│  │   Am    │   F     │   C     │   G     │                │
│  └─────────┴─────────┴─────────┴─────────┘                │
│                                                            │
│  ┌─────────────────────────────────────────┐    Compás 3  │
│  │                 Em (4 beats)            │  acorde largo │
│  └─────────────────────────────────────────┘               │
│                                                            │
│  ... (scroll horizontal)                                    │
└────────────────────────────────────────────────────────────┘
```

#### Algoritmo de Alineación Chords → Beats

```
INPUT:
  chords: [{ start: 0.0, end: 8.5, chord: "Em" }, ...]
  beats:  [0.0, 0.5, 1.0, 1.5, 2.0, ...]
  downbeats: [0.0, 2.0, 4.0, ...]  (cada 4 beats en 4/4)
  timeSignature: "4/4"

PROCESS:
  1. beatsPerBar = parseTimeSignature("4/4") → 4
  2. Para cada beat en beats:
       - Encontrar qué chord suena en ese beat:
           chord = chords.find(c => c.start <= beat_time && c.end > beat_time)
       - Alinear: cada beat tiene un acorde
  3. Agrupar beats en compases:
       measures = []
       for i in range(0, len(beats), beatsPerBar):
           measureBeats = beats[i : i + beatsPerBar]
           measureChords = [findChord(b) for b in measureBeats]
           measures.push({ number: i/beatsPerBar + 1, beats: measureBeats, chords: measureChords })
  4. Si un acorde ocupa varios beats consecutivos, se renderiza
     como celda combinada (colspan) o se repite el nombre.

OUTPUT:
  measures: [
    { number: 1, beats: [0.0, 0.5, 1.0, 1.5], chords: ["Em", "Em", "C", "C"] },
    { number: 2, beats: [2.0, 2.5, 3.0, 3.5], chords: ["G", "G", "D", "D"] },
    ...
  ]
```

#### Merging de Celdas (Acordes largos)

Optimización visual: si un mismo acorde ocupa beats consecutivos dentro de un compás, se puede mostrar como una celda más ancha (span). Esto reduce el ruido visual de tener "C | C | C | C" repetido.

```
SIN MERGE:  |  C  |  C  |  G  |  G  |
CON MERGE:  |  C (2 beats)  |  G (2 beats)  |
```

Implementación: en cada compás, fusionar secuencias del mismo acorde:

```typescript
function mergeBeatChords(beats: number[], chords: string[]): BeatCell[] {
  const cells: BeatCell[] = []
  for (let i = 0; i < beats.length; i++) {
    const prev = cells[cells.length - 1]
    if (prev && prev.chord === chords[i]) {
      prev.span++
      prev.endTime = beats[i]
    } else {
      cells.push({
        chord: chords[i],
        span: 1,
        startTime: beats[i],
        endTime: beats[i],
        beatIndex: i,
      })
    }
  }
  return cells
}
```

#### Props y Estados

| Prop/State | Tipo | Default | Descripción |
|-----------|------|---------|-------------|
| `store.chords` | `Chord[]` | `[]` | Acordes detectados |
| `store.beats` | `number[]` | `[]` | Tiempos de beats |
| `store.downbeats` | `number[]` | `[]` | Tiempos de downbeats |
| `store.bpm` | `number` | `0` | Beats por minuto |
| `store.timeSignature` | `string` | `'4/4'` | Time signature detectado |
| `store.currentTime` | `number` | `0` | Tiempo actual del video |
| `beatActive` | `boolean` | `false` | Parpadeo al cambiar de beat |

#### Sincronización con Video

```typescript
// Calcular el beat activo actual
const currentBeatIndex = computed(() => {
  const t = store.currentTime
  return store.beats.findIndex((b, i) => {
    const next = store.beats[i + 1] ?? Infinity
    return b <= t && t < next
  })
})

// Calcular el compás activo
const currentMeasure = computed(() => {
  if (currentBeatIndex.value < 0) return -1
  const beatsPerBar = parseTimeSignature(store.timeSignature)
  return Math.floor(currentBeatIndex.value / beatsPerBar)
})
```

#### Layout: CSS Grid

```html
<div class="beat-grid overflow-x-auto">
  <div
    v-for="(measure, mi) in measures"
    :key="mi"
    class="measure-group flex"
    :class="{ 'is-active': mi === currentMeasure }"
  >
    <!-- Número de compás -->
    <div class="measure-number text-xs text-gray-400 w-8 shrink-0 pt-2">
      {{ mi + 1 }}
    </div>

    <!-- Grid de beats del compás -->
    <div
      class="measure-grid grid gap-px"
      :style="{
        gridTemplateColumns: `repeat(${beatsPerBar}, minmax(64px, 1fr))`
      }"
    >
      <div
        v-for="(cell, bi) in measure.cells"
        :key="bi"
        class="beat-cell relative px-2 py-3 text-center font-mono font-bold text-sm rounded
               transition-all duration-75 border"
        :class="[
          cell.beatIndex === currentBeatIndex
            ? 'bg-indigo-600 text-white scale-105 z-10 border-indigo-500 ring-2 ring-indigo-300'
            : 'bg-white text-gray-700 border-gray-200 hover:bg-gray-50'
        ]"
        :style="{
          gridColumn: `span ${cell.span}`
        }"
      >
        {{ cell.chord }}
        <div class="text-[10px] font-normal text-gray-400 mt-0.5">
          {{ formatBeatPosition(cell.beatIndex, beatsPerBar) }}
        </div>
      </div>
    </div>

    <!-- Barra de compás -->
    <div class="bar-line w-px bg-gray-300 mx-1 self-stretch" />
  </div>
</div>
```

### 5.6 Integración en ChordDisplay.vue

Modificar `ChordDisplay.vue` para que el toggle de viewMode sea un ciclo de 3 modos:

```typescript
const viewModes = ['horizontal', 'vertical', 'beatgrid'] as const
type ViewMode = typeof viewModes[number]

function toggleView() {
  const idx = viewModes.indexOf(viewMode.value)
  viewMode.value = viewModes[(idx + 1) % viewModes.length]
}
```

Y en el template:

```html
<template v-if="viewMode === 'horizontal'">
  <!-- existing horizontal timeline -->
</template>

<template v-else-if="viewMode === 'vertical'">
  <!-- existing vertical grid -->
</template>

<template v-else-if="viewMode === 'beatgrid'">
  <BeatGrid
    v-if="store.beats.length > 0"
    :chords="store.chords"
    :beats="store.beats"
    :downbeats="store.downbeats"
    :bpm="store.bpm"
    :time-signature="store.timeSignature"
    :current-time="store.currentTime"
  />
  <div v-else class="text-center py-8 text-gray-400 text-sm">
    Beat data not available. Try switching to horizontal view.
  </div>
</template>
```

### 5.7 Iconos de View Mode

El botón de toggle en ChordDisplay muestra un icono diferente para cada modo:

```html
<button @click="toggleView" title="Toggle view">
  <!-- horizontal: 3 líneas horizontales -->
  <svg v-if="viewMode === 'horizontal'">...</svg>
  <!-- vertical: grid 2x2 -->
  <svg v-else-if="viewMode === 'vertical'">...</svg>
  <!-- beatgrid: grid + metrónomo -->
  <svg v-else>...</svg>
</button>
```

---

## 6. Data Flow Completo

```
USUARIO: Pega URL → hace clic en "Analyze"
  │
  ▼
submitUrl(url)
  │
  ├─ POST /api/analyze              → chords (cacheados o detectados)
  │   └─ store.chords = result.chords
  │
  └─ POST /api/analyze/beats        → beats (cacheados o detectados)
      └─ store.beats = result.beats
          store.downbeats = result.downbeats
          store.bpm = result.bpm
          store.timeSignature = result.time_signature
  │
  ▼
status = 'success'
  │
  ▼
USUARIO: Cambia viewMode a 'beatgrid'
  │
  ▼
BeatGrid.vue se monta
  │
  ├─ Computed: measures[]
  │   └─ Para cada compás:
  │       ├─ Calcular beats del compás (según timeSignature)
  │       ├─ Asignar chord a cada beat
  │       └─ Fusionar celdas consecutivas mismo acorde
  │
  └─ watch(currentTime):
      └─ Calcular currentBeatIndex + currentMeasure
          └─ Aplicar clases CSS de beat activo + scroll
```

---

## 7. Algoritmo de Time Signature Detection

### 7.1 Enfoque librosa (heurístico)

```
INPUT: y (audio), sr, beat_times, tempo

1. Calcular onset_strength envelope (energía por frame)
2. Samplear onset strength en cada beat
3. Probar distintas agrupaciones (2, 3, 4, 6 beats por compás)
4. Para cada agrupación:
   - Calcular score = mean(strength[downbeats]) / mean(strength[otros beats])
   - Score > threshold → candidato válido
5. Seleccionar agrupación con mayor score
6. Mapear: 2→"2/4", 3→"3/4", 4→"4/4", 6→"6/8"
```

Limitaciones:
- No funciona bien en música sin acentos fuertes (ambient, electrónica)
- Puede fallar en compases irregulares (5/4, 7/8)
- En esos casos: default a "4/4"

### 7.2 Enfoque madmom (preciso)

```
INPUT: audio_path

1. RNNDownBeatProcessor → red neuronal que clasifica cada beat como
   "downbeat (beat 1)", "beat 2", "beat 3", "beat 4"
2. DBNDownBeatTrackingProcessor → HMM que secuencia las etiquetas
3. Output: lista de [time, beat_number]
4. beat_number=1 → downbeat
5. max(beat_number) → beats_per_bar
6. Mapear a time signature string
```

Ventajas:
- Entrenado en miles de canciones etiquetadas manualmente
- Detecta downbeats reales (no heurísticos)
- Identifica 3/4 vs 4/4 vs 6/8 con alta precisión

### 7.3 Fallback Strategy

```
if madmom.available:
    usar MadmomBeatDetector
elif librosa:
    usar LibrosaBeatDetector (con heurística de time sig)
else:
    error: no beat detectors available
```

---

## 8. Medidas de Beat Accuracy

| Métrica | librosa | madmom |
|---------|---------|--------|
| Beat precision (F-measure) | ~0.80-0.85 | ~0.92-0.96 |
| Downbeat precision | No detecta (heurístico) | ~0.85-0.92 |
| Time signature | Heurístico (limitado) | Detectado por red neuronal |
| BPM accuracy | ±2% | ±1% |
| Tiempo de procesamiento (3min song) | ~5s | ~15s (carga modelo) |

---

## 9. Plan de Implementación

### Fase 1: Backend Beat Detection (Estimado: 3-4h)

| Tarea | Archivos | Dependencias |
|-------|----------|-------------|
| 1.1 Crear `beat_detection/` package | `backend/app/services/beat_detection/__init__.py` | — |
| 1.2 `base.py`: `BeatTrack` + `BeatDetectorStrategy` | `backend/app/services/beat_detection/base.py` | — |
| 1.3 `librosa_beat.py`: `LibrosaBeatDetector` | `backend/app/services/beat_detection/librosa_beat.py` | librosa |
| 1.4 `madmom_beat.py`: `MadmomBeatDetector` (opcional) | `backend/app/services/beat_detection/madmom_beat.py` | madmom |
| 1.5 `factory.py`: `BeatDetectorFactory` + registros | `backend/app/services/beat_detection/factory.py` | — |
| 1.6 Extender `Song` model con beat fields | `backend/app/models.py` | — |
| 1.7 Agregar schemas `AnalyzeBeatsRequest/Response` | `backend/app/schemas.py` | — |
| 1.8 Agregar ruta `POST /api/analyze/beats` | `backend/app/routers/songs.py` | — |
| 1.9 Tests para LibrosaBeatDetector | `backend/tests/test_beat_detector.py` | — |
| 1.10 Tests para endpoint /api/analyze/beats | `backend/tests/test_analyze.py` | — |

#### Criterios de aceptación Fase 1
- [ ] `BeatDetectorFactory.create("librosa")` devuelve detector funcional
- [ ] `POST /api/analyze/beats` con URL válida devuelve beats, downbeats, bpm, time_signature
- [ ] `POST /api/analyze/beats` cachea resultados (segundo request → instant)
- [ ] Si madmom está instalado, `POST /api/analyze/beats?beat_detector=madmom` funciona
- [ ] Si madmom no está instalado, error 400 claro
- [ ] Tests unitarios con señales sintéticas (metrónomo a BPM conocido)
- [ ] Tests de cache: misma URL dos veces → segundo request usa SQLite
- [ ] `pytest tests/ -v` pasa sin errores

### Fase 2: Frontend BeatGrid (Estimado: 5-6h)

| Tarea | Archivos | Dependencias |
|-------|----------|-------------|
| 2.1 Agregar tipos `BeatResult` a mock data y API | `frontend/app/services/mockData.ts`, `api.ts` | Fase 1 |
| 2.2 `analyzeSongBeats()` en API client | `frontend/app/services/api.ts` | Fase 1 |
| 2.3 Extender store con `beats`, `downbeats`, `bpm`, `timeSignature`, `viewMode: 'beatgrid'` | `frontend/app/stores/song.ts` | — |
| 2.4 `generateMockBeats()` para modo mock | `frontend/app/stores/song.ts` | — |
| 2.5 Llamar `analyzeBeats()` después de `submitUrl()` | `frontend/app/stores/song.ts` | 2.2, 2.3 |
| 2.6 **Crear `BeatGrid.vue`**: | `frontend/app/components/BeatGrid.vue` | 2.3, 2.4 |
| 2.6.a Algoritmo de alineación chords→beats | | |
| 2.6.b Agrupación en compases según timeSignature | | |
| 2.6.c Render con CSS Grid, bar lines, números de compás | | |
| 2.6.d Merging de celdas (acordes que ocupan >1 beat) | | |
| 2.6.e Sincronización con currentTime (beat activo) | | |
| 2.6.f Auto-scroll horizontal al beat activo | | |
| 2.6.g Degradación elegante si no hay beats | | |
| 2.7 Integrar BeatGrid en ChordDisplay con toggle 3-way | `frontend/app/components/ChordDisplay.vue` | 2.6 |
| 2.8 Actualizar mock data con beats sintéticos | `frontend/app/services/mockData.ts` | — |
| 2.9 Probar flujo completo con mock + real | — | — |

#### Criterios de aceptación Fase 2
- [ ] Toggle de view mode cicla: horizontal → vertical → beatgrid
- [ ] BeatGrid renderiza compases con time signature header
- [ ] Cada celda es un beat con el chord correcto
- [ ] Acordes que ocupan múltiples beats se fusionan visualmente
- [ ] Beat activo se resalta en sincronía con el video
- [ ] Navegación: número de compás visible, scroll automático
- [ ] Mock data genera beats sintéticos creíbles
- [ ] Degradación: si no hay beats, muestra mensaje y permite cambiar de modo

### Fase 3: Refinamientos (Estimado: 2-3h)

| Tarea | Prioridad |
|-------|-----------|
| 3.1 Tap BPM: permitir al usuario ajustar BPM manualmente si la detección falla | Media |
| 3.2 Time signature override: el usuario puede elegir 4/4 si el detectado es incorrecto | Media |
| 3.3 Compases colapsables: si un compás tiene el mismo acorde todo el compás, mostrar como una celda grande con el nombre del acorde | Baja |
| 3.4 Colorear celdas por tónica (C=red, G=blue, etc.) | Baja |
| 3.5 Strum pattern: indicar dirección del strum (down/up) si se detecta | Baja |
| 3.6 Exportar beat grid como imagen/PDF | Baja |

---

## 10. Mock Data — Beats Sintéticos

Para poder desarrollar y testear el frontend sin backend, se generan beats sintéticos a partir de la duración de la canción:

| Canción | BPM calculado | Time Sig | Beats | Compases |
|---------|--------------|----------|-------|----------|
| In the End (Linkin Park) | ~86 | 4/4 | ~310 | ~77 |
| Sweet Child O' Mine (Guns N' Roses) | ~126 | 4/4 | ~747 | ~186 |
| Smoke on the Water (Deep Purple) | ~115 | 4/4 | ~575 | ~143 |

**Algoritmo de generación:**
```typescript
function generateBeats(duration: number, bpm: number): BeatTrack {
  const interval = 60 / bpm
  const count = Math.floor(duration / interval)
  const beats = Array.from({ length: count }, (_, i) => i * interval)
  // Asumir 4/4 como default
  const downbeats = beats.filter((_, i) => i % 4 === 0)
  return { beats, downbeats, bpm, timeSignature: '4/4' }
}
```

Los valores de BPM están hardcodeados por canción en el mock para que sean realistas:

```typescript
const mockBpms: Record<string, number> = {
  'eVTXPUF4Oz4': 86,    // In the End
  '1w7OgIMMRc4': 126,   // Sweet Child O' Mine
  '6Ejga4kJUts': 115,   // Smoke on the Water
}
```

---

## 11. Tests

### Backend — `tests/test_beat_detector.py`

```python
import numpy as np
import soundfile as sf
import pytest
from app.services.beat_detection.librosa_beat import LibrosaBeatDetector
from app.services.beat_detection.base import BeatTrack


@pytest.fixture
def detector():
    return LibrosaBeatDetector()


def create_metronome(bpm: float, duration: float, sr: int = 22050) -> np.ndarray:
    """Generar señal de metrónomo a BPM específico para testing."""
    interval = 60.0 / bpm
    n_samples = int(sr * duration)
    t = np.linspace(0, duration, n_samples, endpoint=False)
    # Click en cada beat
    signal = np.zeros(n_samples, dtype=np.float32)
    beat_samples = np.arange(0, n_samples, int(interval * sr))
    for bs in beat_samples:
        if bs < n_samples:
            # Impulso gaussiano
            env = np.exp(-0.5 * ((t[bs:bs+int(0.05*sr)] - t[bs]) / 0.01) ** 2)
            signal[bs:bs+len(env)] = env * 0.5
    return signal


def test_detect_bpm_120(detector):
    sr = 22050
    y = create_metronome(120, 10.0, sr)
    track = detector.detect((y, sr))
    assert abs(track.bpm - 120) < 5
    assert len(track.beats) > 5


def test_detect_bpm_80(detector):
    sr = 22050
    y = create_metronome(80, 10.0, sr)
    track = detector.detect((y, sr))
    assert abs(track.bpm - 80) < 5
    assert len(track.beats) > 5


def test_beat_track_structure(detector):
    sr = 22050
    y = create_metronome(120, 5.0, sr)
    track = detector.detect((y, sr))
    assert isinstance(track, BeatTrack)
    assert isinstance(track.beats, list)
    assert isinstance(track.downbeats, list)
    assert isinstance(track.bpm, float)
    assert isinstance(track.time_signature, str)
    assert len(track.beats) > 0
    assert len(track.downbeats) > 0


def test_downbeats_are_subset_of_beats(detector):
    sr = 22050
    y = create_metronome(120, 10.0, sr)
    track = detector.detect((y, sr))
    for db in track.downbeats:
        assert db in track.beats or any(abs(db - b) < 0.01 for b in track.beats)


def test_silence_returns_empty(detector):
    sr = 22050
    silence = np.zeros(int(sr * 3), dtype=np.float32)
    track = detector.detect((silence, sr))
    assert len(track.beats) == 0 or track.bpm == 0


def test_time_signature_is_valid(detector):
    valid_ts = {"2/4", "3/4", "4/4", "6/8"}
    sr = 22050
    y = create_metronome(120, 10.0, sr)
    track = detector.detect((y, sr))
    assert track.time_signature in valid_ts


def test_detector_name(detector):
    assert detector.name == "librosa"


def test_detector_capabilities(detector):
    caps = detector.capabilities
    assert "bpm" in caps
    assert "beats" in caps


def test_beats_are_ordered(detector):
    sr = 22050
    y = create_metronome(120, 10.0, sr)
    track = detector.detect((y, sr))
    for i in range(1, len(track.beats)):
        assert track.beats[i] > track.beats[i - 1]


def test_downbeats_are_ordered(detector):
    sr = 22050
    y = create_metronome(120, 10.0, sr)
    track = detector.detect((y, sr))
    for i in range(1, len(track.downbeats)):
        assert track.downbeats[i] > track.downbeats[i - 1]
```

### Backend — Tests de Integración

En `tests/test_analyze.py`:

```python
def test_analyze_beats_endpoint(client):
    response = client.post("/api/analyze/beats", json={
        "url": "https://www.youtube.com/watch?v=4-43lLKaqBQ",
        "beat_detector": "librosa",
    })
    assert response.status_code == 200
    data = response.json()
    assert "beats" in data
    assert "downbeats" in data
    assert "bpm" in data
    assert "time_signature" in data
    assert len(data["beats"]) > 0
    assert data["bpm"] > 0


def test_analyze_beats_cache(client):
    # Primer request
    r1 = client.post("/api/analyze/beats", json={
        "url": "https://www.youtube.com/watch?v=4-43lLKaqBQ",
    })
    # Segundo request (cache hit)
    r2 = client.post("/api/analyze/beats", json={
        "url": "https://www.youtube.com/watch?v=4-43lLKaqBQ",
    })
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["bpm"] == r2.json()["bpm"]


def test_analyze_beats_invalid_url(client):
    response = client.post("/api/analyze/beats", json={
        "url": "not-a-url",
    })
    assert response.status_code == 400


def test_analyze_beats_unknown_detector(client):
    response = client.post("/api/analyze/beats", json={
        "url": "https://www.youtube.com/watch?v=4-43lLKaqBQ",
        "beat_detector": "nonexistent",
    })
    assert response.status_code == 400
```

### Frontend — Tests Visuales Planificados

Con Playwright CLI:

```bash
# 1. Abrir app
playwright-cli open http://localhost:3000

# 2. Ingresar URL y analizar
playwright-cli fill input 'https://www.youtube.com/watch?v=eVTXPUF4Oz4'
playwright-cli click 'button:has-text("Analyze")'

# 3. Esperar resultado y cambiar a beat grid
playwright-cli wait-for selector=.beat-grid
playwright-cli click 'button[title="Toggle view"]'

# 4. Verificar que se renderizan compases
playwright-cli snapshot beat-grid-mode
```

---

## 12. Estructura de Archivos — Cambios y Nuevos

```
backend/
├── app/
│   ├── services/
│   │   ├── beat_detection/                  ★ NUEVO
│   │   │   ├── __init__.py
│   │   │   ├── base.py                      BeatTrack, BeatDetectorStrategy
│   │   │   ├── librosa_beat.py              LibrosaBeatDetector
│   │   │   ├── madmom_beat.py               MadmomBeatDetector (opcional)
│   │   │   └── factory.py                   BeatDetectorFactory
│   ├── models.py                            + bpm, time_signature, beats_json, downbeats_json, beat_detector
│   ├── schemas.py                           + AnalyzeBeatsRequest, AnalyzeBeatsResponse
│   ├── routers/
│   │   └── songs.py                         + POST /api/analyze/beats
│   └── config.py                            ya tiene beat_detector field
├── tests/
│   ├── test_beat_detector.py                ★ NUEVO (unitario + metrónomo)
│   └── test_analyze.py                      + test_analyze_beats_*

frontend/
├── app/
│   ├── components/
│   │   ├── BeatGrid.vue                     ★ NUEVO
│   │   └── ChordDisplay.vue                 + viewMode='beatgrid', toggle 3-way
│   ├── stores/
│   │   └── song.ts                          + beats, downbeats, bpm, timeSignature, analyzeBeats()
│   └── services/
│       ├── mockData.ts                      + BeatResult type, mockBpms, generateMockBeats()
│       └── api.ts                           + analyzeSongBeats()
```

**Total: ~12 archivos modificados o creados** (sin contar paquetes/`__init__.py`).

---

## 13. Riesgos y Mitigaciones

| Riesgo | Impacto | Probabilidad | Mitigación |
|--------|---------|-------------|------------|
| madmom no compila en Windows | Sin downbeats reales | Alta | Backup con librosa (siempre disponible); error message claro |
| Beat detection lento (>30s) | UX degradada | Media | Cache en SQLite; mostrar spinner con mensaje; ejecutar en background thread |
| Silencio/ruido produce beats falsos | Grid nonsense | Media | Validación: si BPM < 30 o > 300, descartar y mostrar warning |
| Time signature incorrecto | Compases mal agrupados | Media | Permitir override manual del usuario (Fase 3) |
| Canciones en 6/8 detectadas como 3/4 | Compás incorrecto | Baja | Heurística adicional: si el downbeat tiene más energía, es más probable 6/8 |
| Frontend sin beats (API offline) | BeatGrid no funciona | Baja | Degradación elegante: mensaje + botón para cambiar a timeline horizontal |

---

## 14. Referencias

- **ChordMiniApp** (repo local): Referencia de implementación con madmom + beat-transformer. Algoritmos de beat tracking validados con canciones reales.
- **librosa beat documentation**: https://librosa.org/doc/main/generated/librosa.beat.beat_track.html
- **madmom RNNBeatProcessor**: https://madmom.readthedocs.io/en/latest/modules/features/beats.html
- **Plan existente**: `docs/plan.md` — Fase B y Fase C describen la feature a alto nivel.
- **SDD existente**: `docs/sdd.md` — Arquitectura general del proyecto.
