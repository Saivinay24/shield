"""Speech to text for an ordinary Linux server, used by the public link."""
import numpy as np


class CpuTranscriber:
    def __init__(self):
        from faster_whisper import WhisperModel
        self._model = WhisperModel("base.en", device="cpu", compute_type="int8")

    def text(self, audio: np.ndarray) -> str:
        parts, _ = self._model.transcribe(audio, language="en", beam_size=1, condition_on_previous_text=False)
        return " ".join(p.text for p in parts).strip()
