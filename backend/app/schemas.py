from pydantic import BaseModel


class AnalyzeRequest(BaseModel):
    url: str


class ChordSchema(BaseModel):
    start: float
    end: float
    chord: str


class AnalyzeResponse(BaseModel):
    video_id: str
    title: str
    artist: str
    duration: float
    chords: list[ChordSchema]
