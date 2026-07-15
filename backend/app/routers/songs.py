import json
import os
import traceback
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_session
from app.models import Song, Chord
from app.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    AnalyzeBeatsRequest,
    AnalyzeBeatsResponse,
    ChordSchema,
    DetectorInfo,
)
from app.services.youtube import extract_audio, extract_video_id
from app.services.audio import load_audio, cleanup
from app.services.chord_detection.factory import ChordDetectorFactory
from app.services.chord_detection.librosa_detector import LibrosaDetector
from app.services.beat_detection.factory import BeatDetectorFactory
from app.config import settings

router = APIRouter(prefix="/api", tags=["songs"])


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze_song(req: AnalyzeRequest, db: Session = Depends(get_session)):
    video_id = extract_video_id(req.url)
    if not video_id:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")

    existing = db.query(Song).filter(
        Song.video_id == video_id,
        Song.detector == req.detector,
    ).first()
    if existing:
        chords = db.query(Chord).filter(Chord.song_id == existing.id).order_by(Chord.start).all()
        return AnalyzeResponse(
            video_id=existing.video_id,
            title=existing.title or "",
            artist=existing.artist or "",
            duration=existing.duration or 0.0,
            detector=existing.detector,
            chords=[ChordSchema(start=c.start, end=c.end, chord=c.chord) for c in chords],
        )

    try:
        info = extract_audio(req.url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to extract audio: {str(e)}")

    try:
        detector = ChordDetectorFactory.create(req.detector)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if hasattr(detector, "available") and not detector.available:
        raise HTTPException(
            status_code=400,
            detail=f"Detector '{req.detector}' is not available on this system. Missing dependencies.",
        )

    if isinstance(detector, LibrosaDetector):
        try:
            y, sr = load_audio(info["audio_path"])
        except Exception as e:
            cleanup(info["audio_path"])
            raise HTTPException(status_code=422, detail=f"Failed to load audio: {str(e)}")

        try:
            chords_data = detector.detect(y, sr)
        except Exception as e:
            traceback.print_exc()
            cleanup(info["audio_path"])
            raise HTTPException(status_code=500, detail=f"Chord detection failed: {str(e)}")

        cleanup(info["audio_path"])
    else:
        try:
            chords_data = detector.detect(info["audio_path"])
        except Exception as e:
            traceback.print_exc()
            cleanup(info["audio_path"])
            raise HTTPException(status_code=500, detail=f"Chord detection failed: {str(e)}")

        cleanup(info["audio_path"])

    song = Song(
        video_id=info["video_id"],
        detector=req.detector,
        title=info["title"],
        artist=info["artist"],
        duration=info["duration"],
    )
    db.add(song)
    db.flush()

    for c in chords_data:
        db.add(Chord(song_id=song.id, start=c.start, end=c.end, chord=c.chord))

    db.commit()

    return AnalyzeResponse(
        video_id=info["video_id"],
        title=info["title"],
        artist=info["artist"],
        duration=info["duration"],
        detector=req.detector,
        chords=[ChordSchema(start=c.start, end=c.end, chord=c.chord) for c in chords_data],
    )


@router.post("/analyze/beats", response_model=AnalyzeBeatsResponse)
def analyze_beats(req: AnalyzeBeatsRequest, db: Session = Depends(get_session)):
    video_id = extract_video_id(req.url)
    if not video_id:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")

    existing = db.query(Song).filter(
        Song.video_id == video_id,
        Song.beat_detector == req.beat_detector,
    ).first()
    if existing and existing.beats_json:
        beats = existing.get_beats()
        downbeats = existing.get_downbeats()
        return AnalyzeBeatsResponse(
            video_id=existing.video_id,
            title=existing.title or "",
            artist=existing.artist or "",
            duration=existing.duration or 0.0,
            beat_detector=req.beat_detector,
            beats=beats,
            downbeats=downbeats,
            bpm=existing.bpm or 0.0,
            time_signature=existing.time_signature or "4/4",
            beats_count=len(beats),
            measures_count=len(downbeats),
        )

    try:
        info = extract_audio(req.url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to extract audio: {str(e)}")

    try:
        detector = BeatDetectorFactory.create(req.beat_detector)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if hasattr(detector, "available") and not detector.available:
        raise HTTPException(
            status_code=400,
            detail=f"Beat detector '{req.beat_detector}' is not available on this system.",
        )

    try:
        y, sr = load_audio(info["audio_path"])
        track = detector.detect((y, sr))
    except Exception as e:
        traceback.print_exc()
        cleanup(info["audio_path"])
        raise HTTPException(status_code=500, detail=f"Beat detection failed: {str(e)}")

    cleanup(info["audio_path"])

    song = Song(
        video_id=info["video_id"],
        detector="librosa",
        beat_detector=req.beat_detector,
        title=info["title"],
        artist=info["artist"],
        duration=info["duration"],
        bpm=track.bpm,
        time_signature=track.time_signature,
    )
    song.set_beats(track.beats)
    song.set_downbeats(track.downbeats)
    db.add(song)
    db.commit()

    return AnalyzeBeatsResponse(
        video_id=info["video_id"],
        title=info["title"],
        artist=info["artist"],
        duration=info["duration"],
        beat_detector=req.beat_detector,
        beats=track.beats,
        downbeats=track.downbeats,
        bpm=track.bpm,
        time_signature=track.time_signature,
        beats_count=len(track.beats),
        measures_count=len(track.downbeats),
    )


@router.get("/detectors", response_model=list[DetectorInfo])
def list_detectors():
    return ChordDetectorFactory.detector_info_list()


@router.get("/health")
def health():
    return {"status": "ok", "version": "1.0.0"}
