import numpy as np
import soundfile as sf
import pytest
from app.services.chord_detection.librosa_detector import (
    LibrosaDetector,
    TEMPLATES,
    NOTES,
)
from app.services.chord_detection.base import ChordResult


@pytest.fixture
def detector():
    return LibrosaDetector()


def test_detect_known_chord(sample_wav, detector):
    y, sr = sf.read(sample_wav)
    chords = detector.detect(y, sr)

    assert len(chords) > 0
    for c in chords:
        assert isinstance(c, ChordResult)
        assert isinstance(c.start, float)
        assert isinstance(c.end, float)
        assert isinstance(c.chord, str)


def test_chord_structure():
    for name, template in TEMPLATES:
        assert isinstance(name, str)
        assert len(template) == 12
        assert np.all((template == 0) | (template == 1))


def test_all_notes_present():
    assert len(NOTES) == 12
    assert NOTES == ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def test_all_templates_present():
    assert len(TEMPLATES) == 24
    names = [t[0] for t in TEMPLATES]
    for note in NOTES:
        assert f"{note}" in names
        assert f"{note}m" in names


def test_detect_silence_returns_empty(detector):
    sr = 22050
    duration = 1.0
    silence = np.zeros(int(sr * duration), dtype=np.float32)
    chords = detector.detect(silence, sr)
    assert len(chords) == 0


def test_detect_pure_noise(detector):
    sr = 22050
    duration = 1.0
    noise = np.random.randn(int(sr * duration)).astype(np.float32) * 0.01
    chords = detector.detect(noise, sr)
    for c in chords:
        assert c.start < c.end
        assert c.end - c.start >= 0.3


def test_c_major_chord_detection(sample_wav, detector):
    y, sr = sf.read(sample_wav)
    chords = detector.detect(y, sr)

    assert len(chords) > 0
    c_major_variants = {"C", "Am", "Em"}
    detected = {c.chord for c in chords}
    assert len(detected & c_major_variants) > 0


def test_chords_are_ordered(sample_wav, detector):
    y, sr = sf.read(sample_wav)
    chords = detector.detect(y, sr)

    for i in range(1, len(chords)):
        assert chords[i].start >= chords[i - 1].end


def test_no_overlapping_chords(sample_wav, detector):
    y, sr = sf.read(sample_wav)
    chords = detector.detect(y, sr)

    for i in range(1, len(chords)):
        assert chords[i].start >= chords[i - 1].end - 0.01


def test_detector_name(detector):
    assert detector.name == "librosa"


def test_detector_capabilities(detector):
    caps = detector.capabilities
    assert "major" in caps
    assert "minor" in caps
