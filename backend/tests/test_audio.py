import os
import tempfile
import numpy as np
import soundfile as sf
import pytest
from app.services.audio import load_audio, cleanup


def test_load_audio_returns_array_and_sr():
    sr = 22050
    duration = 0.5
    t = np.linspace(0, duration, int(sr * duration))
    signal = np.sin(2 * np.pi * 440 * t)

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        sf.write(f.name, signal, sr)
        path = f.name

    try:
        y, sr_out = load_audio(path)
        assert isinstance(y, np.ndarray)
        assert sr_out == sr
        assert len(y) > 0
    finally:
        cleanup(path)
        assert not os.path.exists(path)


def test_load_audio_raises_on_missing_file():
    with pytest.raises(Exception):
        load_audio("/nonexistent/file.wav")


def test_cleanup_removes_file():
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name

    assert os.path.exists(path)
    cleanup(path)
    assert not os.path.exists(path)


def test_cleanup_missing_file_does_not_raise():
    cleanup("/nonexistent/file.wav")
