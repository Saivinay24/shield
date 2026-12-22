"""UI preview only. The voice models are stand-ins: a tone, a fixed score, a fixed transcript.

Never used for a demo, a recording or a number. Run: uv run uvicorn --factory shield.preview:app
"""
import numpy as np

from .engines import SAMPLE_RATE
from .server import create_app


class Tone:
    def speak(self, reference, text):
        t = np.arange(6 * SAMPLE_RATE) / SAMPLE_RATE
        return (0.1 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


class AlwaysCloned:
    def score(self, audio):
        return 0.95


class Silent:
    def text(self, audio):
        return ""


def app():
    return create_app(Tone(), AlwaysCloned(), Silent())
