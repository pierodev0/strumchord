import numpy as np
import librosa

from app.services.beat_detection.base import BeatDetectorStrategy, BeatTrack


class LibrosaBeatDetector(BeatDetectorStrategy):
    name = "librosa"

    @property
    def capabilities(self) -> list[str]:
        return ["bpm", "beats"]

    def _tempo_val(self, tempo) -> float:
        arr = np.atleast_1d(np.asarray(tempo, dtype=float))
        return float(round(float(arr[0]), 1))

    def detect(self, audio_input, sr: int | None = None) -> BeatTrack:
        if isinstance(audio_input, tuple):
            y, sr = audio_input
        else:
            y, sr = librosa.load(audio_input, sr=sr or 22050)

        tempo, beat_frames = librosa.beat.beat_track(
            y=y, sr=sr,
            units='frames',
            trim=True,
        )
        bpm = self._tempo_val(tempo)
        beat_times = librosa.frames_to_time(beat_frames, sr=sr).tolist()

        if len(beat_times) < 2:
            return BeatTrack(
                beats=[],
                downbeats=[],
                bpm=bpm,
                time_signature="4/4",
            )

        ts, beats_per_bar = self._infer_time_signature(y, sr, beat_times, bpm)

        downbeats = beat_times[::beats_per_bar]

        return BeatTrack(
            beats=beat_times,
            downbeats=downbeats,
            bpm=bpm,
            time_signature=ts,
        )

    def _infer_time_signature(
        self, y, sr, beat_times: list[float], tempo: float
    ) -> tuple[str, int]:
        onset_env = librosa.onset.onset_strength(y=y, sr=sr)

        beat_frames = librosa.time_to_frames(np.array(beat_times), sr=sr).astype(int)
        beat_frames = np.clip(beat_frames, 0, len(onset_env) - 1)

        if len(beat_frames) == 0:
            return "4/4", 4

        onset_at_beats = onset_env[beat_frames]

        if len(onset_at_beats) < 4:
            return "4/4", 4

        candidates = {2: "2/4", 3: "3/4", 4: "4/4", 6: "6/8"}
        best_score = -1.0
        best_bar_size = 4

        for bar_size in candidates:
            n_groups = len(onset_at_beats) // bar_size
            if n_groups < 2:
                continue
            n_total = n_groups * bar_size
            groups = onset_at_beats[:n_total].reshape(-1, bar_size)
            downbeats_strength = float(np.mean(groups[:, 0]))
            other_strength = float(np.mean(groups[:, 1:]))
            if other_strength > 0:
                score = downbeats_strength / other_strength
            else:
                score = 0
            if score > best_score:
                best_score = score
                best_bar_size = bar_size

        if best_bar_size == 6:
            ts = "6/8"
        else:
            ts = candidates[best_bar_size]
        return ts, best_bar_size
