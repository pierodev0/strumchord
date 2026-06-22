import librosa
import numpy as np


def load_audio(path: str, sr: int = 22050) -> tuple[np.ndarray, int]:
    y, sr = librosa.load(path, sr=sr, mono=True)
    return y, sr


def cleanup(path: str) -> None:
    import os
    if os.path.exists(path):
        os.remove(path)
