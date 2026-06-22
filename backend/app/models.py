from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, func, UniqueConstraint
from app.database import Base


class Song(Base):
    __tablename__ = "songs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    video_id = Column(String, nullable=False)
    detector = Column(String, nullable=False, default="librosa")
    title = Column(String, nullable=True)
    artist = Column(String, nullable=True)
    duration = Column(Float, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("video_id", "detector", name="uq_song_video_detector"),
    )


class Chord(Base):
    __tablename__ = "chords"

    id = Column(Integer, primary_key=True, autoincrement=True)
    song_id = Column(Integer, ForeignKey("songs.id"), nullable=False)
    start = Column(Float, nullable=False)
    end = Column(Float, nullable=False)
    chord = Column(String, nullable=False)
