"""Score recordings the detector never trained on. Above 0 raises a warning.

uv run --extra mac python scripts/check_recordings.py genuine|cloned file...     (needs ffmpeg)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from shield.engines import SAMPLE_RATE, from_pcm16
from shield.listener import OnnxListener

LONG, listener, out = 4 * SAMPLE_RATE, OnnxListener(), {}
for f in sys.argv[2:]:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = from_pcm16(raw)
    out[Path(f).stem] = [round(listener.margin(a[i:i + LONG]), 1) for i in range(0, max(1, len(a) - LONG + 1), LONG // 2)]
warned = sum(max(m) >= 0 for m in out.values())
print(json.dumps({"kind": sys.argv[1], "recordings": len(out), "warned": warned, "margins": out}))
