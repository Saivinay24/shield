"""Make the hosted version's sample call in the cloner's own built-in voice. Nobody is cloned.

uv run --extra mac python scripts/make_sample_call.py samples/sample_call.wav
"""
import sys
import wave
from pathlib import Path

from shield.engines import SAMPLE_RATE, to_pcm16
from shield.listener import OnnxListener
from shield.mac import MacCloner, MacTranscriber
from shield.server import SAMPLE_NAME, SAMPLE_RUPEES, SCRIPT

audio = MacCloner().speak(None, SCRIPT.format(name=SAMPLE_NAME, amount=f"{SAMPLE_RUPEES:,}"))
Path(sys.argv[1]).parent.mkdir(exist_ok=True)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(1), w.setsampwidth(2), w.setframerate(SAMPLE_RATE)
    w.writeframes(to_pcm16(audio))
listener, window = OnnxListener(), 4 * SAMPLE_RATE
scores = [round(listener.score(audio[max(0, end - window):end]), 2) for end in range(2 * SAMPLE_RATE, len(audio) + 1, SAMPLE_RATE // 2)]
print(round(len(audio) / SAMPLE_RATE, 1), "s; scores each half second from 2 s:", scores)
print(MacTranscriber().text(audio))
