import numpy as np
import librosa
from collections import Counter
from app.services.chord_detection.base import ChordDetectorStrategy, ChordResult

NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

MAJOR_TEMPLATE = np.array([1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0], dtype=float)
MINOR_TEMPLATE = np.array([1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0], dtype=float)

TEMPLATES: list[tuple[str, np.ndarray]] = []
for i in range(12):
    TEMPLATES.append((f"{NOTES[i]}", np.roll(MAJOR_TEMPLATE, i)))
    TEMPLATES.append((f"{NOTES[i]}m", np.roll(MINOR_TEMPLATE, i)))


class LibrosaDetector(ChordDetectorStrategy):
    @property
    def name(self) -> str:
        return "librosa"

    @property
    def capabilities(self) -> list[str]:
        return ["major", "minor"]

    def detect(self, audio_input, sr: int | None = None, hop_length: int = 512) -> list[ChordResult]:
        y, sr = audio_input, sr
        chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop_length)
        frames_per_second = sr / hop_length
        raw_frames: list[tuple[float, str | None]] = []

        for i in range(chroma.shape[1]):
            frame = chroma[:, i]
            norm = np.linalg.norm(frame)
            if norm < 1e-6:
                raw_frames.append((i / frames_per_second, None))
                continue

            frame_norm = frame / norm
            best_score = -1.0
            best_chord = NOTES[0]

            for chord_name, template in TEMPLATES:
                score = float(np.dot(frame_norm, template))
                if score > best_score:
                    best_score = score
                    best_chord = chord_name

            raw_frames.append((i / frames_per_second, best_chord if best_score > 0.3 else None))

        smoothed = self._smooth(raw_frames)
        return self._segments(smoothed)

    def _smooth(self, raw_frames: list[tuple[float, str | None]]) -> list[tuple[float, str | None]]:
        if len(raw_frames) < 3:
            return raw_frames
        smoothed: list[tuple[float, str | None]] = []
        for i in range(len(raw_frames)):
            start = max(0, i - 1)
            end = min(len(raw_frames), i + 2)
            chords_window = [f[1] for f in raw_frames[start:end] if f[1] is not None]
            if chords_window:
                most_common = Counter(chords_window).most_common(1)[0][0]
                smoothed.append((raw_frames[i][0], most_common))
            else:
                smoothed.append((raw_frames[i][0], None))
        return smoothed

    def _segments(self, smoothed: list[tuple[float, str | None]], min_duration: float = 0.3) -> list[ChordResult]:
        chords: list[ChordResult] = []
        current_chord: str | None = None
        current_start = 0.0

        for timestamp, chord_name in smoothed:
            if chord_name is None:
                if current_chord is not None:
                    duration = timestamp - current_start
                    if duration >= min_duration:
                        chords.append(ChordResult(
                            start=round(current_start, 2),
                            end=round(timestamp, 2),
                            chord=current_chord,
                        ))
                    current_chord = None
                continue

            if chord_name == current_chord:
                continue

            if current_chord is not None:
                duration = timestamp - current_start
                if duration >= min_duration:
                    chords.append(ChordResult(
                        start=round(current_start, 2),
                        end=round(timestamp, 2),
                        chord=current_chord,
                    ))

            current_chord = chord_name
            current_start = timestamp

        if current_chord is not None:
            last_time = smoothed[-1][0] if smoothed else 0.0
            duration = last_time - current_start
            if duration >= min_duration:
                chords.append(ChordResult(
                    start=round(current_start, 2),
                    end=round(last_time, 2),
                    chord=current_chord,
                ))

        return chords
