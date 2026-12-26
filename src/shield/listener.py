"""The voice detector: a frozen speech model and one linear layer, on this machine only.

It gives a warning. It never releases money, so a miss still meets the owner's phone.
"""
from pathlib import Path

import numpy as np

from .engines import SAMPLE_RATE

MODELS = Path(__file__).resolve().parents[2] / "models"


class OnnxListener:
    def __init__(self, models: Path = MODELS):
        import onnxruntime as ort
        head = np.load(models / "head.npz")
        self._w, self._b, self._alarm_at = head["w"], float(head["b"]), float(head["alarm_at"])
        self._net = ort.InferenceSession(str(models / "features.onnx"), providers=["CPUExecutionProvider"])

        self._net.run(None, {"audio": np.zeros((1, SAMPLE_RATE), np.float32)})  # the first run is slow

    def features(self, audio: np.ndarray) -> np.ndarray:
        x = (audio - audio.mean()) / (audio.std() + 1e-7)
        return self._net.run(None, {"audio": x[None].astype(np.float32)})[0]

    def margin(self, audio: np.ndarray) -> float:
        """Distance from the alarm line, which was fixed on genuine speech at a 2% false alarm budget."""
        return float(self.features(audio) @ self._w + self._b) - self._alarm_at

    def score(self, audio: np.ndarray) -> float:
        """0 to 1, where 0.8 is the alarm line."""
        return float(1 / (1 + np.exp(-np.clip(self.margin(audio), -30, 30) - np.log(4))))
