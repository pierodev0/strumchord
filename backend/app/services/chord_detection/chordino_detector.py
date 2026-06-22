from app.services.chord_detection.base import ChordDetectorStrategy, ChordResult


class ChordinoDetector(ChordDetectorStrategy):
    def __init__(self):
        self._available = self._check_available()

    @property
    def name(self) -> str:
        return "chordino"

    @property
    def capabilities(self) -> list[str]:
        return ["major", "minor", "7th", "maj7", "min7", "dim", "aug", "sus4", "sus2"]

    def _check_available(self) -> bool:
        try:
            from chord_extractor.extractors import Chordino
            Chordino()
            return True
        except Exception:
            return False

    @property
    def available(self) -> bool:
        return self._available

    def detect(self, audio_input, sr: int | None = None) -> list[ChordResult]:
        if isinstance(audio_input, str):
            path = audio_input
        else:
            raise TypeError("ChordinoDetector requires an audio file path")

        from chord_extractor.extractors import Chordino
        chordino = Chordino()
        chords = chordino.extract(path)

        segments: list[ChordResult] = []
        current = None
        current_start = 0.0

        for c in chords:
            chord_name = c.chord
            ts = c.timestamp

            if chord_name == current:
                continue

            if current is not None:
                segments.append(ChordResult(
                    start=round(current_start, 2),
                    end=round(ts, 2),
                    chord=current,
                ))

            current = chord_name
            current_start = ts

        if current is not None and chords:
            last_ts = chords[-1].timestamp
            if last_ts > current_start:
                segments.append(ChordResult(
                    start=round(current_start, 2),
                    end=round(last_ts, 2),
                    chord=current,
                ))

        return segments
