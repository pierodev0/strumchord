from app.services.beat_detection.base import BeatDetectorStrategy
from app.services.beat_detection.librosa_beat import LibrosaBeatDetector


class BeatDetectorFactory:
    _detectors: dict[str, type[BeatDetectorStrategy]] = {}

    @classmethod
    def register(cls, name: str, detector_cls: type[BeatDetectorStrategy]) -> None:
        cls._detectors[name] = detector_cls

    @classmethod
    def create(cls, detector_type: str) -> BeatDetectorStrategy:
        if detector_type not in cls._detectors:
            available = list(cls._detectors.keys())
            raise ValueError(
                f"Unknown beat detector '{detector_type}'. Available: {available}"
            )
        return cls._detectors[detector_type]()

    @classmethod
    def list_detectors(cls) -> list[str]:
        return list(cls._detectors.keys())

    @classmethod
    def detector_info_list(cls) -> list[dict]:
        result = []
        for name, detector_cls in cls._detectors.items():
            try:
                instance = detector_cls()
                available = getattr(instance, "available", True)
                caps = instance.capabilities
            except Exception:
                available = False
                caps = []
            result.append({
                "name": name,
                "available": available,
                "capabilities": caps,
            })
        return result


BeatDetectorFactory.register("librosa", LibrosaBeatDetector)

try:
    from app.services.beat_detection.madmom_beat import MadmomBeatDetector
    BeatDetectorFactory.register("madmom", MadmomBeatDetector)
except ImportError:
    pass
