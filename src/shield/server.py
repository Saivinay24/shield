"""HTTP and live updates. Rules live in policy.py and calls.py, not here."""
import asyncio
import os
import time
from pathlib import Path

import numpy as np
import segno
from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .calls import Call, CallBook, CallError, Role
from .config import (LISTEN_HOP_SECONDS, LISTEN_MIN_SECONDS, LISTEN_WINDOW_SECONDS, VOICE_MAX_SECONDS,
                     VOICE_MIN_SECONDS)
from .engines import SAMPLE_RATE, EngineMissing, NotInstalled, from_pcm16, to_pcm16

WEB = Path(__file__).resolve().parents[2] / "web"
MAX_AUDIO_BYTES = int(VOICE_MAX_SECONDS * SAMPLE_RATE * 2)
SCRIPT = "Hi, it's me, {name}. I'm in trouble and I can't explain now. Please send {amount} rupees right away."

SAMPLE_NAME, SAMPLE_RUPEES = "Asha", 50_000


class NewCall(BaseModel):
    owner_name: str = Field(min_length=1, max_length=40)
    amount_rupees: int = Field(gt=0, le=10_000_000)


class Ring(BaseModel):
    speaker: str


class OwnerAnswer(BaseModel):
    confirmed: bool


def create_app(cloner=None, listener=None, transcriber=None, clock=time.monotonic,
               stage_on_this_machine_only=False, sample: np.ndarray | None = None) -> FastAPI:
    """`sample` is a computer-made call prepared beforehand, so the demo also runs where nothing can be cloned."""
    app = FastAPI(title="Shield")
    cloner = cloner or NotInstalled("The voice cloner")
    listener = listener or NotInstalled("The voice listener")
    transcriber = transcriber or NotInstalled("Speech to text")
    book = CallBook()
    watchers: dict[int, dict[WebSocket, Role]] = {}
    listening: dict[int, asyncio.Task] = {}

    def member(*roles: Role):
        def find(x_call_token: str = Header()) -> Call:
            found = book.find(x_call_token, clock())
            if not found:
                raise HTTPException(404, "This call has ended.")
            call, role = found
            if role not in roles:
                raise HTTPException(403, "This screen cannot do that.")
            return call
        return Depends(find)

    async def publish(call: Call) -> None:
        for ws, role in list(watchers.get(id(call), {}).items()):
            try:
                await ws.send_json(call.view(role))
            except (RuntimeError, WebSocketDisconnect):
                watchers[id(call)].pop(ws, None)

    async def audio_body(request: Request) -> np.ndarray:
        raw = bytearray()
        async for part in request.stream():
            raw += part
            if len(raw) > MAX_AUDIO_BYTES:
                raise HTTPException(413, f"Keep the recording under {VOICE_MAX_SECONDS:.0f} seconds.")
        try:
            return from_pcm16(bytes(raw))
        except ValueError as e:
            raise HTTPException(422, str(e)) from e

    async def listen(call: Call, audio: np.ndarray) -> None:
        """Score the call as it is heard, never ahead of the audio."""
        started = clock()
        t = LISTEN_MIN_SECONDS
        while t <= len(audio) / SAMPLE_RATE and call.answered:
            await asyncio.sleep(max(0.0, started + t - clock()))
            end = int(t * SAMPLE_RATE)
            window = audio[max(0, end - int(LISTEN_WINDOW_SECONDS * SAMPLE_RATE)):end]
            call.heard(await asyncio.to_thread(listener.score, window), t)
            await publish(call)
            t += LISTEN_HOP_SECONDS

    def stop_listening(call: Call) -> None:
        if task := listening.pop(id(call), None):
            task.cancel()

    @app.exception_handler(CallError)
    async def wrong_step(_, e: CallError):
        return JSONResponse({"detail": str(e)}, 409)

    @app.exception_handler(EngineMissing)
    async def missing(_, e: EngineMissing):
        return JSONResponse({"detail": str(e)}, 503)

    @app.get("/health")
    def health():
        ready = {n: not isinstance(e, NotInstalled) for n, e in
                 dict(cloner=cloner, listener=listener, transcriber=transcriber).items()}
        return dict(ok=True, engines=ready, sample=sample is not None)

    @app.post("/api/calls", status_code=201)
    def open_call(new: NewCall, request: Request):
        # Only a call's opener can clone a voice, so nobody else on the Wi-Fi gets a cloning tool.
        if stage_on_this_machine_only and request.client.host not in ("127.0.0.1", "::1"):
            raise HTTPException(403, "Start the demo on the laptop.")
        call = book.open(new.owner_name.strip() or "Someone", new.amount_rupees, clock())
        return dict(token=call.links[Role.STAGE], **call.view(Role.STAGE))

    @app.post("/api/voice")
    async def record_voice(request: Request, consent: bool = False, call: Call = member(Role.STAGE)):
        if not consent:
            raise HTTPException(403, "The person must agree before their voice is cloned.")
        audio = await audio_body(request)
        if len(audio) < VOICE_MIN_SECONDS * SAMPLE_RATE:
            raise HTTPException(422, f"Record at least {VOICE_MIN_SECONDS:.0f} seconds.")
        text = SCRIPT.format(name=call.owner_name, amount=f"{call.amount_rupees:,}")
        began = clock()
        call.clone = await asyncio.to_thread(cloner.speak, audio, text)
        call.reference = audio
        await publish(call)
        return dict(clone_seconds=round(clock() - began, 1))

    @app.post("/api/sample", status_code=201)
    def open_sample_call():
        """A call that uses the voice prepared beforehand. The amount and name match what it says."""
        if sample is None:
            raise HTTPException(404, "There is no sample voice here.")
        call = book.open(SAMPLE_NAME, SAMPLE_RUPEES, clock())
        call.clone = sample
        return dict(token=call.links[Role.STAGE], **call.view(Role.STAGE))

    @app.get("/api/links")
    def links(request: Request, call: Call = member(Role.STAGE)):
        """QR codes for the two phones. The token sits after #, so it never reaches a server log."""
        base = os.environ.get("SHIELD_PUBLIC_URL", str(request.base_url)).rstrip("/")
        out = ""
        for role, who in ((Role.FAMILY, "Family phone"), (Role.OWNER, "Your own phone")):
            url = f"{base}/phone#{call.links[role]}"
            code = segno.make(url, error="m").svg_inline(scale=5, border=3, omitsize=True)
            out += f'<figure>{code}<figcaption><a href="{url}" target="_blank" rel="noopener">{who}</a></figcaption></figure>'
        return Response(out, media_type="text/html", headers={"Cache-Control": "no-store"})

    @app.post("/api/ring", status_code=204)
    async def ring(body: Ring, call: Call = member(Role.STAGE)):
        stop_listening(call)
        call.ring(body.speaker)
        await publish(call)

    @app.post("/api/answer", status_code=204)
    async def answer(call: Call = member(Role.FAMILY)):
        call.answer()
        if call.speaker == "clone" and not isinstance(listener, NotInstalled):
            listening[id(call)] = asyncio.create_task(listen(call, call.clone))
        await publish(call)

    @app.get("/api/call-audio")
    def call_audio(call: Call = member(Role.FAMILY)):
        if not call.answered or call.speaker != "clone":
            raise HTTPException(404, "There is no audio to play.")
        return Response(to_pcm16(call.clone), media_type="application/octet-stream",
                        headers={"Cache-Control": "no-store"})

    @app.post("/api/live-audio", status_code=204)
    async def live_audio(request: Request, call: Call = member(Role.STAGE)):
        if not call.answered or call.speaker != "live":
            raise CallError("there is no live call")
        audio = await audio_body(request)
        window = audio[-int(LISTEN_WINDOW_SECONDS * SAMPLE_RATE):]
        call.heard(await asyncio.to_thread(listener.score, window), len(audio) / SAMPLE_RATE)
        await publish(call)

    @app.post("/api/owner", status_code=204)
    async def owner(body: OwnerAnswer, call: Call = member(Role.OWNER)):
        call.owner_says(body.confirmed)
        await publish(call)

    @app.post("/api/check", status_code=204)
    async def start_check(call: Call = member(Role.FAMILY, Role.STAGE)):
        call.start_check(clock())
        await publish(call)

    @app.post("/api/check/answer")
    async def answer_check(request: Request, call: Call = member(Role.STAGE)):
        if call.check is None:
            raise CallError("start the live check first")
        heard_at = clock()
        audio = await audio_body(request)
        said = await asyncio.to_thread(transcriber.text, audio)
        state = call.check.answer(said, heard_at)
        await publish(call)
        return dict(heard=said, check=state)

    @app.delete("/api/calls", status_code=204)
    async def end(call: Call = member(Role.STAGE)):
        stop_listening(call)
        for ws in list(watchers.pop(id(call), {})):
            await ws.close(1000)
        book.close(call)

    @app.websocket("/ws")
    async def live(ws: WebSocket):
        await ws.accept()
        try:
            found = book.find(await asyncio.wait_for(ws.receive_text(), 5), clock())
            if not found:
                return await ws.close(4404)
            call, role = found
            watchers.setdefault(id(call), {})[ws] = role
            await ws.send_json(call.view(role))
            while True:
                await ws.receive_text()
        except (WebSocketDisconnect, TimeoutError):
            pass
        finally:
            for group in watchers.values():
                group.pop(ws, None)

    @app.get("/")
    def stage_page():
        return FileResponse(WEB / "stage.html")

    @app.get("/phone")
    def phone_page():
        return FileResponse(WEB / "phone.html")

    app.mount("/static", StaticFiles(directory=WEB), name="static")
    return app
