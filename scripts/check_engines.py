"""Run the real cloner and transcriber once: uv run --extra mac python scripts/check_engines.py voice.wav"""
import sys
import time
import wave

import mlx.core as mx

from shield.engines import SAMPLE_RATE, from_pcm16, to_pcm16
from shield.livecheck import LiveCheck
from shield.mac import MacCloner, MacTranscriber
from shield.server import SCRIPT

with wave.open(sys.argv[1]) as w:
    assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (SAMPLE_RATE, 1, 2), "need 16 kHz mono 16-bit"
    voice = from_pcm16(w.readframes(w.getnframes()))


def timed(label, run):
    t = time.monotonic()
    out = run()
    print(f"{label}: {time.monotonic() - t:.1f} s, peak model memory {mx.get_peak_memory() / 1e9:.1f} GB", flush=True)
    return out


cloner = timed("load cloner", MacCloner)
words = timed("load transcriber", MacTranscriber)
for i in range(2):
    clone = timed(f"clone {i + 1}", lambda: cloner.speak(voice, SCRIPT.format(name="Asha", amount="50,000")))
print(f"clone is {len(clone) / SAMPLE_RATE:.1f} s long")
print("heard:", timed("transcribe", lambda: words.text(clone)))
if len(sys.argv) > 2:
    with wave.open(sys.argv[2], "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SAMPLE_RATE)
        w.writeframes(to_pcm16(clone))
