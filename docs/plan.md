# StrumChord — Plan de Arquitectura

## Diseño: Strategy Pattern

Separar la lógica de detección en estrategias intercambiables con interfaz común.

---

## Fase A — Refactor Backend a Strategy Pattern

### Estructura nueva

```
backend/app/services/
├── chord_detection/
│   ├── __init__.py
│   ├── base.py                  # Abstract base: ChordDetectorStrategy
│   ├── librosa_detector.py      # Strategy A: template matching (actual)
│   ├── chordino_detector.py     # Strategy B: Chordino via chord-extractor
│   └── factory.py               # Factory + registry
├── beat_detection/              # (Fase B)
├── analysis/                    # (Fase B)
├── youtube.py                   # sin cambios
└── audio.py                     # sin cambios
```

### `base.py` — Interfaz común

```python
@dataclass
class ChordResult:
    start: float        # segundos
    end: float          # segundos
    chord: str          # ej: "Am", "Cmaj7", "G7", "F#dim"

class ChordDetectorStrategy(ABC):
    @abstractmethod
    def detect(self, audio_input, sr: int | None = None) -> list[ChordResult]: ...
    @property
    def name(self) -> str: ...
    @property
    def capabilities(self) -> list[str]: ...
```

### `librosa_detector.py` — Strategy A

- Código actual de `chord_detector.py` migrado
- Template matching sobre chroma CQT
- Input: `(y: np.ndarray, sr: int)`
- Sin dependencias extra en Windows
- Detecta ~24 chords (maj/min)

### `chordino_detector.py` — Strategy B

- Usa `chord-extractor` → Chordino (NNLS Chroma + HMM)
- Input: `audio_path: str`
- Detecta ~80+ tipos (maj, min, 7th, maj7, min7, dim, aug, sus4, sus2, etc.)
- Requiere: `pip install chord-extractor vamp`
- Requiere: Vamp Plugin Pack (Chordino + NNLS Chroma) instalado manualmente en Windows

### `factory.py`

```python
class ChordDetectorFactory:
    _detectors: dict[str, type[ChordDetectorStrategy]] = {}

    @classmethod
    def create(cls, detector_type: str) -> ChordDetectorStrategy: ...
    @classmethod
    def register(cls, name: str, detector_cls: type[ChordDetectorStrategy]): ...
```

### `config.py`

```python
CHORD_DETECTOR: str = "librosa"   # o "chordino"
```

### `songs.py` — flujo actualizado

```python
detector = ChordDetectorFactory.create(settings.CHORD_DETECTOR)
if isinstance(detector, LibrosaDetector):
    y, sr = load_audio(info["audio_path"])
    chords_data = detector.detect((y, sr))
else:
    chords_data = detector.detect(info["audio_path"])
```

---

## Fase B — Beat Detection + Alineación

### `beat_detection/base.py`

```python
@dataclass
class BeatTrack:
    beats: list[float]             # tiempos en segundos de cada beat
    bpm: float
    time_signature: tuple[int, int]  # ej: (4,4) o (3,4)

class BeatDetectorStrategy(ABC):
    @abstractmethod
    def detect(self, audio_input, sr) -> BeatTrack: ...
```

### `beat_detection/librosa_beat.py`

- `librosa.beat.beat_track` para beats y BPM
- Estimación simple de time signature analizando patrón de acentos

### `analysis/analyzer_service.py` — Orquestador

```python
class AnalyzerService:
    def __init__(self, chord_detector, beat_detector):
        ...
    def analyze(self, audio_path) -> AnalysisResult:
        beats = self.beat_detector.detect(audio_path)
        chords = self.chord_detector.detect(audio_path)
        # Alinear chords a beats
        return AnalysisResult(chords=aligned, beats=beats, measures=measures)
```

### `ChordResult` extendido

```python
@dataclass
class ChordResult:
    start: float
    end: float
    chord: str
    start_beat: int      # índice del beat donde empieza
    end_beat: int        # índice del beat donde termina
    measure: int         # compás
    beats_span: int      # cuántos beats ocupa
```

---

## Fase C — Frontend: Measure Grid

Grid final con compases y beats:

```
4/4
|  Am   |  Am  |  C   |  G   |    ← acorde por beat
  beat1   beat2  beat3  beat4

| Dm . . . . . . . . . . . . . |  ← acorde ocupa compás entero
  beat1  beat2  beat3  beat4

3/4
|  Am  |  C   |  G   |
  beat1  beat2  beat3
```

```html
<div v-for="measure in measures" class="measure">
  <div v-for="beat in measure.beats" class="beat"
       :style="{ width: chordSpan(beat) + '%' }">
    {{ beat.chord }}
  </div>
  <div class="barline" />
</div>
```

El modo horizontal actual (proporcional al tiempo) se mantiene como alternativa.

---

## Dependencias

```txt
# Fase A
chord-extractor
vamp

# Fase B
# (ninguna extra — librosa ya tiene beat_track)

# Manual (Windows)
Vamp Plugin Pack → https://github.com/vamp-plugins/vamp-plugin-pack/releases
```

---

## Estado

- [x] Fase A: Strategy Pattern + Chordino
  - `GET /api/detectors` devuelve detectores disponibles con capabilities
  - `POST /api/analyze` acepta `detector` en el body
  - Frontend: selector de detector en SearchBar, badge detector en la timeline
  - Si el detector no está disponible: error message claro
- [ ] Fase B: Beat detection + alineación
- [ ] Fase C: Measure grid en frontend
