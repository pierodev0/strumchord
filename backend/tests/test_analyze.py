from unittest.mock import patch
import pytest
from app.schemas import AnalyzeResponse, ChordSchema


def test_analyze_invalid_url(client):
    response = client.post("/api/analyze", json={"url": "https://google.com"})
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid YouTube URL"


def test_analyze_empty_body(client):
    response = client.post("/api/analyze", json={})
    assert response.status_code == 422


def test_analyze_missing_field(client):
    response = client.post("/api/analyze", json={})
    assert response.status_code == 422


def test_analyze_response_schema():
    chords = [
        ChordSchema(start=0.0, end=1.0, chord="C"),
        ChordSchema(start=1.0, end=2.0, chord="G"),
    ]
    resp = AnalyzeResponse(
        video_id="test123",
        title="Test Song",
        artist="Test Artist",
        duration=120.0,
        detector="librosa",
        chords=chords,
    )
    data = resp.model_dump()
    assert data["video_id"] == "test123"
    assert data["title"] == "Test Song"
    assert data["artist"] == "Test Artist"
    assert data["duration"] == 120.0
    assert len(data["chords"]) == 2
    assert data["chords"][0]["chord"] == "C"
    assert data["chords"][0]["start"] == 0.0
    assert data["chords"][0]["end"] == 1.0


@patch("app.routers.songs.extract_video_id")
@patch("app.routers.songs.extract_audio")
@patch("app.routers.songs.load_audio")
@patch("app.services.chord_detection.librosa_detector.LibrosaDetector.detect")
def test_analyze_cache(mock_detect, mock_load, mock_extract, mock_vid, client):
    mock_vid.return_value = "cachetest"
    mock_extract.return_value = {
        "video_id": "cachetest",
        "title": "Test",
        "artist": "Artist",
        "duration": 30.0,
        "audio_path": "/tmp/test.wav",
    }
    mock_load.return_value = (None, 22050)
    from app.services.chord_detection.base import ChordResult
    mock_detect.return_value = [
        ChordResult(start=0.0, end=5.0, chord="Am"),
    ]

    response1 = client.post("/api/analyze", json={"url": "https://www.youtube.com/watch?v=cachetest"})
    assert response1.status_code == 200
    data1 = response1.json()
    assert data1["video_id"] == "cachetest"

    response2 = client.post("/api/analyze", json={"url": "https://www.youtube.com/watch?v=cachetest"})
    assert response2.status_code == 200
    data2 = response2.json()
    assert data2["video_id"] == "cachetest"
    assert data2["title"] == "Test"
    assert len(data2["chords"]) == 1
    assert data2["chords"][0]["chord"] == "Am"
