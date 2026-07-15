from pydantic import BaseModel


class AnalyzeRequest(BaseModel):
    url: str
    detector: str = "librosa"


class ChordSchema(BaseModel):
    start: float
    end: float
    chord: str


class AnalyzeResponse(BaseModel):
    video_id: str
    title: str
    artist: str
    duration: float
    detector: str
    chords: list[ChordSchema]


class AnalyzeBeatsRequest(BaseModel):
    url: str
    beat_detector: str = "librosa"


class AnalyzeBeatsResponse(BaseModel):
    video_id: str
    title: str
    artist: str
    duration: float
    beat_detector: str
    beats: list[float]
    downbeats: list[float]
    bpm: float
    time_signature: str
    beats_count: int
    measures_count: int


class DetectorInfo(BaseModel):
    name: str
    available: bool
    capabilities: list[str]
