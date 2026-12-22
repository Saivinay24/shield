"""What the call needs from voice models. Any model that fits these can be plugged in."""
from typing import Protocol

import numpy as np

SAMPLE_RATE = 16_000


class Cloner(Protocol):
    def speak(self, reference: np.ndarray, text: str) -> np.ndarray:
        """Say `text` in the reference voice. Mono float32 at SAMPLE_RATE, in and out."""


class Listener(Protocol):
    def score(self, audio: np.ndarray) -> float:
        """Probability from 0 to 1 that this audio is synthetic."""


class Transcriber(Protocol):
    def text(self, audio: np.ndarray) -> str:
        """The words that were said."""


class EngineMissing(RuntimeError):
    """Raised when a step needs a model that is not installed."""


class NotInstalled:
    """Stands in for a missing model. It fails loudly and never returns a made-up result."""

    def __init__(self, what: str):
        self.what = what

    def _fail(self, *_):
        raise EngineMissing(f"{self.what} is not installed")

    speak = score = text = _fail


def from_pcm16(raw: bytes) -> np.ndarray:
    if len(raw) % 2:
        raise ValueError("audio must be 16-bit samples")
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0


def to_pcm16(audio: np.ndarray) -> bytes:
    return (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
