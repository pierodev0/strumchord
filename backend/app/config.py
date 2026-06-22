from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    app_name: str = "strumchord"
    app_version: str = "1.0.0"
    debug: bool = True

    temp_dir: str = str(Path(__file__).resolve().parent.parent / "temp")
    db_path: str = str(Path(__file__).resolve().parent.parent / "data" / "strumchord.db")

    host: str = "0.0.0.0"
    port: int = 8000

    max_duration_seconds: int = 900
    processing_timeout_seconds: int = 120

    cors_origins: str = "http://localhost:3000,http://localhost:3001,http://localhost:5173"

    chord_detector: str = "librosa"
    beat_detector: str = "librosa"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
