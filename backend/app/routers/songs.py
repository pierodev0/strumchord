import os
import traceback
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_session
from app.models import Song, Chord
from app.schemas import AnalyzeRequest, AnalyzeResponse, ChordSchema
from app.services.youtube import extract_audio, extract_video_id
from app.services.audio import load_audio, cleanup
from app.services.chord_detector import detect_chords

router = APIRouter(prefix="/api", tags=["songs"])


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze_song(req: AnalyzeRequest, db: Session = Depends(get_session)):
    video_id = extract_video_id(req.url)
    if not video_id:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")

    existing = db.query(Song).filter(Song.video_id == video_id).first()
    if existing:
        chords = db.query(Chord).filter(Chord.song_id == existing.id).order_by(Chord.start).all()
        return AnalyzeResponse(
            video_id=existing.video_id,
            title=existing.title or "",
            artist=existing.artist or "",
            duration=existing.duration or 0.0,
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
        y, sr = load_audio(info["audio_path"])
    except Exception as e:
        cleanup(info["audio_path"])
        raise HTTPException(status_code=422, detail=f"Failed to load audio: {str(e)}")

    try:
        chords_data = detect_chords(y, sr)
    except Exception as e:
        traceback.print_exc()
        cleanup(info["audio_path"])
        raise HTTPException(status_code=500, detail=f"Chord detection failed: {str(e)}")

    cleanup(info["audio_path"])

    song = Song(
        video_id=info["video_id"],
        title=info["title"],
        artist=info["artist"],
        duration=info["duration"],
    )
    db.add(song)
    db.flush()

    for cd in chords_data:
        db.add(Chord(song_id=song.id, start=cd["start"], end=cd["end"], chord=cd["chord"]))

    db.commit()

    return AnalyzeResponse(
        video_id=info["video_id"],
        title=info["title"],
        artist=info["artist"],
        duration=info["duration"],
        chords=[ChordSchema(**c) for c in chords_data],
    )


@router.get("/health")
def health():
    return {"status": "ok", "version": "1.0.0"}
