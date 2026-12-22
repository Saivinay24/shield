"""Real voice models on an Apple Silicon Mac. Nothing leaves the machine.

MLX keeps its GPU stream per thread, so every model loads and runs on one worker thread.
That also stops two models from competing for memory at the same moment.
"""
from concurrent.futures import ThreadPoolExecutor
from math import gcd

import numpy as np

from .engines import SAMPLE_RATE

CLONER_MODEL = "mlx-community/chatterbox-turbo-4bit"
WORDS_MODEL = "mlx-community/whisper-small-mlx"
MLX_CACHE_BYTES = 256 * 1024 * 1024  # MLX otherwise keeps freed memory, which fills a 16 GB Mac

_worker = ThreadPoolExecutor(1, thread_name_prefix="mlx")


def _on_worker(run, *args):
    return _worker.submit(run, *args).result()


def _to_call_rate(audio: np.ndarray, rate: int) -> np.ndarray:
    from scipy.signal import resample_poly
    k = gcd(rate, SAMPLE_RATE)
    return resample_poly(audio, SAMPLE_RATE // k, rate // k).astype(np.float32)


class MacCloner:
    def __init__(self):
        _on_worker(self._load)

    def _load(self):
        import mlx.core as mx
        from mlx_audio.tts.utils import load_model
        mx.set_cache_limit(MLX_CACHE_BYTES)
        self._model = load_model(CLONER_MODEL)

    def speak(self, reference: np.ndarray, text: str) -> np.ndarray:
        return _on_worker(self._speak, reference, text)

    def _speak(self, reference, text):
        import mlx.core as mx
        parts = [np.array(r.audio, dtype=np.float32) for r in
                 self._model.generate(text=text, ref_audio=reference, sample_rate=SAMPLE_RATE, exaggeration=0.0)]
        mx.clear_cache()
        return _to_call_rate(np.concatenate(parts), self._model.sample_rate)


class MacTranscriber:
    def __init__(self):
        self.text(np.zeros(SAMPLE_RATE, dtype=np.float32))  # load now, not in front of the judges

    def text(self, audio: np.ndarray) -> str:
        return _on_worker(self._text, audio)

    def _text(self, audio):
        import mlx.core as mx
        import mlx_whisper
        out = mlx_whisper.transcribe(audio, path_or_hf_repo=WORDS_MODEL, language="en", temperature=0.0,
                                     condition_on_previous_text=False)
        mx.clear_cache()
        return out["text"].strip()
