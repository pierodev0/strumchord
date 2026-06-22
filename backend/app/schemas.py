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


class DetectorInfo(BaseModel):
    name: str
    available: bool
    capabilities: list[str]
