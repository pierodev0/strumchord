from app.services.chord_detection.base import ChordDetectorStrategy
from app.services.chord_detection.librosa_detector import LibrosaDetector


class ChordDetectorFactory:
    _detectors: dict[str, type[ChordDetectorStrategy]] = {}

    @classmethod
    def register(cls, name: str, detector_cls: type[ChordDetectorStrategy]) -> None:
        cls._detectors[name] = detector_cls

    @classmethod
    def create(cls, detector_type: str) -> ChordDetectorStrategy:
        if detector_type not in cls._detectors:
            available = list(cls._detectors.keys())
            raise ValueError(f"Unknown detector '{detector_type}'. Available: {available}")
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


ChordDetectorFactory.register("librosa", LibrosaDetector)

try:
    from app.services.chord_detection.chordino_detector import ChordinoDetector
    ChordDetectorFactory.register("chordino", ChordinoDetector)
except ImportError:
    pass

try:
    from app.services.chord_detection.btc_detector import BTCDetector
    ChordDetectorFactory.register("btc", BTCDetector)
except ImportError:
    pass
