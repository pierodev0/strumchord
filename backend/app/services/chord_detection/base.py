from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ChordResult:
    start: float
    end: float
    chord: str


class ChordDetectorStrategy(ABC):
    @abstractmethod
    def detect(self, audio_input, sr: int | None = None) -> list[ChordResult]:
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @property
    def capabilities(self) -> list[str]:
        return []
