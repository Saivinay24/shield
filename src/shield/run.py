"""Start the demo: uv run --extra mac shield

Open the printed laptop address on this machine. Phones on the same Wi-Fi scan the QR codes.
"""
import os
import socket

import uvicorn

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


def main() -> None:
    from .mac import MacCloner, MacTranscriber
    print("Loading the voice models")
    app = create_app(MacCloner(), None, MacTranscriber(), stage_on_this_machine_only=True)
    os.environ.setdefault("SHIELD_PUBLIC_URL", f"http://{lan_address()}:{PORT}")
    print(f"Laptop: http://localhost:{PORT}\nPhones: scan the codes, same Wi-Fi ({os.environ['SHIELD_PUBLIC_URL']})")
    print("Voice detector: not installed. Payments are still held and checked, without a cloned-voice warning.")
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning")
