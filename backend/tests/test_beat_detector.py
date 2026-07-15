import numpy as np
import pytest
from app.services.beat_detection.librosa_beat import LibrosaBeatDetector
from app.services.beat_detection.base import BeatTrack


def create_metronome(bpm: float, duration: float, sr: int = 22050) -> np.ndarray:
    interval = 60.0 / bpm
    n_samples = int(sr * duration)
    t = np.linspace(0, duration, n_samples, endpoint=False)
    signal = np.zeros(n_samples, dtype=np.float32)
    beat_samples = np.arange(0, n_samples, int(interval * sr))
    for bs in beat_samples:
        if bs < n_samples:
            end = min(bs + int(0.05 * sr), n_samples)
            env = np.exp(-0.5 * ((t[bs:end] - t[bs]) / 0.01) ** 2)
            signal[bs:end] = env * 0.5
    return signal


@pytest.fixture
def detector():
    return LibrosaBeatDetector()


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


def test_downbeats_are_subset_of_beats(detector):
    sr = 22050
    y = create_metronome(120, 10.0, sr)
    track = detector.detect((y, sr))
    for db in track.downbeats:
        assert any(abs(db - b) < 0.01 for b in track.beats)


def test_silence_returns_empty_or_zero(detector):
    sr = 22050
    silence = np.zeros(int(sr * 3), dtype=np.float32)
    track = detector.detect((silence, sr))
    assert len(track.beats) == 0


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
