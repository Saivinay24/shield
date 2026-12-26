"""Play the whole story against the real models, with times. No stand-ins.

uv run --extra mac python scripts/check_app.py voice.wav      (16 kHz mono 16-bit, 6 to 20 s, with consent)

macOS `say` reads the live phrase, standing in for the real person. That tests the words and the
release rule. It says nothing about telling a person from a machine.
"""
import json
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

from fastapi.testclient import TestClient

from shield.listener import OnnxListener
from shield.mac import MacCloner, MacTranscriber
from shield.server import create_app


def pcm(path):
    with wave.open(str(path)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
        return w.readframes(w.getnframes())


def spoken(text):
    out = Path(tempfile.mkdtemp()) / "said.wav"
    subprocess.run(["say", "-v", "Samantha", "-r", "150", "-o", out, "--data-format=LEI16@16000", text], check=True)
    return pcm(out)


report = {}
voice = pcm(sys.argv[1])
with TestClient(create_app(MacCloner(), OnnxListener(), MacTranscriber())) as web:
    new = web.post("/api/calls", json=dict(owner_name="Asha", amount_rupees=50000)).json()
    head = lambda t: {"X-Call-Token": t}
    stage, family, owner = (head(t) for t in (new["token"], new["links"]["family"], new["links"]["owner"]))
    r = web.post("/api/voice?consent=true", content=voice, headers=stage)
    report["clone_seconds"] = r.json()["clone_seconds"]

    def state():
        with web.websocket_connect("/ws") as ws:
            ws.send_text(new["token"])
            return ws.receive_json()

    web.post("/api/ring", json=dict(speaker="clone"), headers=stage)
    web.post("/api/answer", headers=family)
    began, report["warned_after_seconds"] = time.monotonic(), None
    while time.monotonic() - began < 8:
        s = state()
        if s["voice"] == "likely_cloned":
            report["warned_after_seconds"] = round(time.monotonic() - began, 1)
            break
        time.sleep(0.1)
    report["clone_score"], report["payment_while_warned"] = state()["score"], state()["payment"]
    web.post("/api/owner", json=dict(confirmed=False), headers=owner)
    report["after_owner_says_no"] = state()["payment"]

    web.post("/api/ring", json=dict(speaker="live"), headers=stage)
    web.post("/api/answer", headers=family)
    web.post("/api/live-audio", content=voice[:4 * 32000], headers=stage)
    s = state()
    report["real_voice"], report["real_voice_score"] = s["voice"], s["score"]
    web.post("/api/owner", json=dict(confirmed=True), headers=owner)
    report["after_owner_says_yes_only"] = state()["payment"]
    web.post("/api/check", headers=family)
    phrase = state()["phrase"]
    began = time.monotonic()
    heard = web.post("/api/check/answer", content=spoken(phrase), headers=stage).json()
    report["phrase"], report["heard"], report["check"] = phrase, heard["heard"], heard["check"]
    report["after_live_check"] = state()["payment"]
print(json.dumps(report, indent=1))
