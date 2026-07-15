from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class BeatTrack:
    beats: list[float]
    downbeats: list[float]
    bpm: float
    time_signature: str


class BeatDetectorStrategy(ABC):
    @abstractmethod
    def detect(self, audio_input, sr: int | None = None) -> BeatTrack:
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @property
    def capabilities(self) -> list[str]:
        return ["bpm", "beats"]
