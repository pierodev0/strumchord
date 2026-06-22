import logging
from pathlib import Path
from typing import Optional

import librosa
import numpy as np
import torch

from app.services.chord_detection.base import ChordDetectorStrategy, ChordResult
from app.services.chord_detection.btc.model import BTC_model
from app.services.chord_detection.btc.config import ModelConfig
from app.services.chord_detection.btc.chords import idx2voca_chord, format_chord_label

logger = logging.getLogger(__name__)

CHECKPOINT_URL = "https://raw.githubusercontent.com/ptnghia-j/ChordMini/main/checkpoints/btc_model_large_voca.pt"
CHECKPOINT_FILENAME = "btc_model_large_voca.pt"


class BTCDetector(ChordDetectorStrategy):
    def __init__(self):
        self._available = None
        self._model: Optional[BTC_model] = None
        self._label_map: Optional[dict[int, str]] = None

    @property
    def name(self) -> str:
        return "btc"

    @property
    def available(self) -> bool:
        if self._available is None:
            self._available = self._try_load_model()
        return self._available

    @property
    def capabilities(self) -> list[str]:
        return ["major", "minor", "dim", "aug", "7th", "6th", "sus", "extended"]

    def _get_checkpoint_path(self) -> Path:
        return Path(__file__).resolve().parent / "btc" / CHECKPOINT_FILENAME

    def _try_load_model(self) -> bool:
        try:
            ckpt_path = self._get_checkpoint_path()
            if not ckpt_path.exists():
                logger.warning("BTC checkpoint not found at %s", ckpt_path)
                return False
            config = ModelConfig()
            self._model = BTC_model(config=config)
            raw = torch.load(str(ckpt_path), map_location='cpu', weights_only=False)
            state_dict = raw.get('model', raw)
            self._model.load_state_dict(state_dict, strict=False)
            self._model.eval()
            self._label_map = idx2voca_chord()
            logger.info("BTC model loaded from %s", ckpt_path)
            return True
        except Exception as e:
            logger.warning("Failed to load BTC model: %s", e)
            return False

    def detect(self, audio_path, sr: int | None = None) -> list[ChordResult]:
        if not self.available:
            raise RuntimeError("BTC detector not available")

        y, sr = librosa.load(audio_path, sr=ModelConfig.sample_rate)
        if len(y) == 0:
            return []

        cqt = np.abs(librosa.cqt(
            y, sr=sr,
            n_bins=ModelConfig.n_bins,
            bins_per_octave=ModelConfig.bins_per_octave,
            hop_length=ModelConfig.hop_length,
            fmin=librosa.note_to_hz('C1'),
        ))
        log_cqt = np.log(cqt + 1e-6).T.astype(np.float32)
        tensor = torch.from_numpy(log_cqt).unsqueeze(0)

        pred_indices = self._model.predict(tensor, smooth=True, kernel_size=9)
        indices = pred_indices.squeeze(0).tolist()
        hop_duration = ModelConfig.hop_length / ModelConfig.sample_rate

        raw_frames: list[tuple[float, str | None]] = []
        for i, idx in enumerate(indices):
            ts = i * hop_duration
            label = self._label_map.get(idx, "X")
            if label in ("N", "X"):
                raw_frames.append((ts, None))
            else:
                raw_frames.append((ts, format_chord_label(label)))

        return self._segments(raw_frames)

    def _segments(self, frames: list[tuple[float, str | None]], min_duration: float = 0.3) -> list[ChordResult]:
        chords: list[ChordResult] = []
        current_chord: str | None = None
        current_start = 0.0

        for timestamp, chord_name in frames:
            if chord_name is None:
                if current_chord is not None:
                    duration = timestamp - current_start
                    if duration >= min_duration:
                        chords.append(ChordResult(
                            start=round(current_start, 2),
                            end=round(timestamp, 2),
                            chord=current_chord,
                        ))
                    current_chord = None
                continue

            if chord_name == current_chord:
                continue

            if current_chord is not None:
                duration = timestamp - current_start
                if duration >= min_duration:
                    chords.append(ChordResult(
                        start=round(current_start, 2),
                        end=round(timestamp, 2),
                        chord=current_chord,
                    ))

            current_chord = chord_name
            current_start = timestamp

        if current_chord is not None:
            last_time = frames[-1][0] if frames else 0.0
            duration = last_time - current_start
            if duration >= min_duration:
                chords.append(ChordResult(
                    start=round(current_start, 2),
                    end=round(last_time, 2),
                    chord=current_chord,
                ))

        return chords
