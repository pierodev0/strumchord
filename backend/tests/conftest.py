import pytest
import tempfile
import os
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db, SessionLocal, engine
from app.config import settings


@pytest.fixture(autouse=True)
def use_temp_db():
    tmpdir = tempfile.mkdtemp()
    original = settings.db_path
    settings.db_path = str(Path(tmpdir) / "test.db")
    engine.dispose()
    init_db()
    yield
    engine.dispose()
    settings.db_path = original
    for f in Path(tmpdir).iterdir():
        f.unlink()
    os.rmdir(tmpdir)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def db_session():
    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture
def sample_wav(tmp_path):
    import numpy as np
    import soundfile as sf

    sr = 22050
    duration = 3.0
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)

    freq_c = 261.63
    freq_e = 329.63
    freq_g = 392.00

    signal = (
        np.sin(2 * np.pi * freq_c * t) * 0.3
        + np.sin(2 * np.pi * freq_e * t) * 0.3
        + np.sin(2 * np.pi * freq_g * t) * 0.3
    )

    path = tmp_path / "c_major.wav"
    sf.write(str(path), signal, sr)
    return str(path)
