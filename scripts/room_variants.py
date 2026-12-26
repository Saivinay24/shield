"""One random room, microphone and noise variant of every English test clip, real and cloned alike.

uv run --extra mac --with soundfile --with scipy python scripts/room_variants.py clips_dir english.npz out.npz
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import fftconvolve, firwin2

from shield.engines import SAMPLE_RATE, from_pcm16, to_pcm16
from shield.listener import OnnxListener

LONG = 4 * SAMPLE_RATE
rng, listener = np.random.default_rng(11), OnnxListener()


def room(a):
    t = np.arange(int(0.3 * SAMPLE_RATE)) / SAMPLE_RATE
    echo = rng.normal(size=len(t)) * np.exp(-t / rng.uniform(0.02, 0.09)) * rng.uniform(0.02, 0.15)
    echo[0] = 1
    a = fftconvolve(a, echo)[:len(a)]
    gains = 10 ** (rng.uniform(-9, 6, 6) / 20)
    a = fftconvolve(a, firwin2(255, [0, 150, 500, 1500, 3500, 8000], gains, fs=SAMPLE_RATE), mode="same")
    hiss = np.cumsum(rng.normal(size=len(a))) if rng.random() < 0.3 else rng.normal(size=len(a))
    hiss = (hiss - hiss.mean()) / hiss.std()
    a = a + hiss * a.std() * 10 ** (-rng.uniform(12, 40) / 20)
    return (a / np.abs(a).max() * rng.uniform(0.1, 0.95)).astype(np.float32)


old = np.load(sys.argv[2])
x, y, speaker = [], [], []
for p in sorted(Path(sys.argv[1]).glob("*.wav")):
    a = sf.read(p, dtype="float32")[0]
    if len(a) < LONG:
        continue
    start = (len(a) - LONG) // 2
    x.append(listener.features(from_pcm16(to_pcm16(room(a)[start:start + LONG]))))
    y.append(int(p.stem.endswith("_clone")))
    speaker.append(p.stem.split("-")[0])
assert set(speaker) == set(old["speaker"].astype(str))
np.savez(sys.argv[3], X=np.stack(x), y=np.array(y), speaker=np.array(speaker))
print(len(y), "variants")
