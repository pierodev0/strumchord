import json
import re
import sys
import shutil
import subprocess
from pathlib import Path
from app.config import settings


YOUTUBE_REGEX = re.compile(
    r"(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})"
)


def extract_video_id(url: str) -> str | None:
    m = YOUTUBE_REGEX.search(url)
    return m.group(1) if m else None


def get_audio_path(video_id: str) -> Path:
    return Path(settings.temp_dir) / f"{video_id}.wav"


def _find_bin(name: str) -> str | None:
    return shutil.which(name)


def _get_metadata(url: str) -> dict:
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--dump-json",
        "--no-playlist",
        "--js-runtime", "deno",
        "--remote-components", "ejs:github",
        url,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=settings.processing_timeout_seconds)
    if result.returncode != 0:
        raise RuntimeError(f"yt-dlp metadata failed: {result.stderr.strip()}")

    data = json.loads(result.stdout.strip().split("\n")[0])
    return {
        "video_id": data.get("id"),
        "title": data.get("title", ""),
        "artist": data.get("channel", ""),
        "duration": float(data.get("duration", 0)),
    }


def extract_audio(url: str) -> dict:
    video_id = extract_video_id(url)
    if not video_id:
        raise ValueError("Invalid YouTube URL")

    metadata = _get_metadata(url)

    if metadata["duration"] > settings.max_duration_seconds:
        raise ValueError(f"Video too long ({metadata['duration']}s > {settings.max_duration_seconds}s max)")

    audio_path = get_audio_path(video_id)

    cmd = [
        sys.executable, "-m", "yt_dlp",
        "-x",
        "--audio-format", "wav",
        "--output", str(audio_path),
        "--no-playlist",
        "--js-runtime", "deno",
        "--remote-components", "ejs:github",
    ]

    ffmpeg_path = _find_bin("ffmpeg")
    if ffmpeg_path:
        cmd.extend(["--ffmpeg-location", str(Path(ffmpeg_path).parent)])

    cmd.append(url)

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=settings.processing_timeout_seconds)

    if result.returncode != 0:
        raise RuntimeError(f"yt-dlp download failed: {result.stderr.strip()}")

    if not audio_path.exists():
        raise RuntimeError(f"Audio file not created at {audio_path}")

    return {
        "video_id": video_id,
        "title": metadata["title"],
        "artist": metadata["artist"],
        "duration": metadata["duration"],
        "audio_path": str(audio_path),
    }
