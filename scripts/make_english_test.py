"""Clone every speaker of a small LibriSpeech set with the demo's own cloner, then embed both.

uv run --extra mac --with soundfile python scripts/make_english_test.py dev-clean-2 out_dir

Real and cloned clips go through the same path: 16 kHz, 16-bit, a 4 second window from the middle.
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

from shield.engines import SAMPLE_RATE, from_pcm16, to_pcm16
from shield.listener import OnnxListener
from shield.mac import MacCloner

LONG = 4 * SAMPLE_RATE
REAL_EACH, CLONES_EACH = 10, 3
out = Path(sys.argv[2])
folders = sorted(p for p in Path(sys.argv[1]).iterdir() if p.is_dir())
lines = [t.split(" ", 1)[1].strip().capitalize() for f in folders for p in sorted(f.rglob("*.trans.txt"))[:1]
         for t in p.read_text().splitlines()[:1] if len(t) > 60]
cloner, listener = MacCloner(), OnnxListener()


def window(a):
    a = from_pcm16(to_pcm16(a))
    start = (len(a) - LONG) // 2
    return a[start:start + LONG]


x, y, speaker = [], [], []


def add(audio, label, who, name):
    x.append(listener.features(window(audio)))
    y.append(label)
    speaker.append(who)
    sf.write(out / f"{name}_{'clone' if label else 'genuine'}.wav", audio, SAMPLE_RATE)


for n, folder in enumerate(folders):
    clips = [(p.stem, sf.read(p, dtype="float32")[0]) for p in sorted(folder.rglob("*.flac"))]
    clips = [(name, a) for name, a in clips if len(a) >= 6 * SAMPLE_RATE][:REAL_EACH]
    for k, (name, real) in enumerate(clips):
        add(real, 0, folder.name, name)
        if k < CLONES_EACH:
            # The clone says somebody else's sentence, as a scammer would.
            fake = cloner.speak(real[:12 * SAMPLE_RATE], lines[(n + k + 1) % len(lines)][:200])
            if len(fake) >= LONG:
                add(fake, 1, folder.name, name)
np.savez(out / "english.npz", X=np.stack(x), y=np.array(y), speaker=np.array(speaker))
print(y.count(0), "genuine,", y.count(1), "clones,", len(set(speaker)), "speakers")
