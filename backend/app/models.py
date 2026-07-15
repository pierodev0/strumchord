import json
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

    bpm = Column(Float, nullable=True)
    time_signature = Column(String, nullable=True)
    beats_json = Column(String, nullable=True)
    downbeats_json = Column(String, nullable=True)
    beat_detector = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint("video_id", "detector", name="uq_song_video_detector"),
    )

    def set_beats(self, beats: list[float]) -> None:
        self.beats_json = json.dumps(beats)

    def get_beats(self) -> list[float]:
        return json.loads(self.beats_json) if self.beats_json else []

    def set_downbeats(self, downbeats: list[float]) -> None:
        self.downbeats_json = json.dumps(downbeats)

    def get_downbeats(self) -> list[float]:
        return json.loads(self.downbeats_json) if self.downbeats_json else []


class Chord(Base):
    __tablename__ = "chords"

    id = Column(Integer, primary_key=True, autoincrement=True)
    song_id = Column(Integer, ForeignKey("songs.id"), nullable=False)
    start = Column(Float, nullable=False)
    end = Column(Float, nullable=False)
    chord = Column(String, nullable=False)
