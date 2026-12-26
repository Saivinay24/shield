"""Start the demo: uv run --extra mac shield

Open the printed laptop address on this machine. Phones on the same Wi-Fi scan the QR codes.
"""
import os
import socket
import wave
from pathlib import Path

import uvicorn

from .engines import SAMPLE_RATE, from_pcm16
from .listener import OnnxListener as Listener
from .server import create_app

PORT = int(os.environ.get("SHIELD_PORT", "8410"))


def lan_address() -> str:
    """This machine's address on the Wi-Fi. Connecting a UDP socket sends nothing."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def sample_call():
    """The call in voices/sample_clone.wav, if there is one: 16 kHz, mono, 16-bit."""
    path = Path(os.environ.get("SHIELD_SAMPLE", "voices/sample_clone.wav"))
    if not path.exists():
        return None
    with wave.open(str(path)) as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (SAMPLE_RATE, 1, 2):
            raise SystemExit(f"{path} must be 16 kHz, mono, 16-bit")
        return from_pcm16(w.readframes(w.getnframes()))


def main() -> None:
    from .mac import MacCloner, MacTranscriber
    print("Loading the voice models")
    app = create_app(MacCloner(), Listener(), MacTranscriber(), stage_on_this_machine_only=True, sample=sample_call())
    os.environ.setdefault("SHIELD_PUBLIC_URL", f"http://{lan_address()}:{PORT}")
    print(f"Laptop: http://localhost:{PORT}\nPhones: scan the codes, same Wi-Fi ({os.environ['SHIELD_PUBLIC_URL']})")
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning")


def hosted() -> None:
    """The public link: a voice cloned beforehand, real detection and a real live check, no cloning."""
    from .portable import CpuTranscriber
    app = create_app(None, Listener(), CpuTranscriber(), sample=sample_call())
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning", proxy_headers=True, forwarded_allow_ips="*")
