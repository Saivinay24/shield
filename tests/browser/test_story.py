"""The demo in a real browser: laptop, family phone and the real person's phone together.

Voice models are stand-ins, so this proves the screens and the flow, not any detection.
Needs Google Chrome. Skipped when it is not installed.
"""
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn

from shield.engines import SAMPLE_RATE
from shield.preview import AlwaysCloned, Tone
from shield.server import create_app

sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright
SHOTS = Path(__file__).resolve().parents[2] / "evidence" / "screens"
PHONE = dict(viewport=dict(width=390, height=844))


class Words:
    said = ""

    def text(self, audio):
        assert len(audio) > SAMPLE_RATE
        return self.said


@pytest.fixture
def words():
    return Words()


@pytest.fixture
def url(words):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(Tone(), AlwaysCloned(), words), port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(5)


@pytest.fixture
def browser():
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream",
                                                          "--use-fake-ui-for-media-stream"])
        except Exception as e:
            pytest.skip(f"Chrome is not available: {e}")
        yield b
        b.close()


def test_clone_is_stopped_then_the_real_person_gets_through(url, browser, words):
    problems = []

    def page(**kw):
        p = browser.new_page(**kw)
        p.on("pageerror", lambda e: problems.append(str(e)))
        p.set_default_timeout(20_000)
        return p

    def shot(p, name):
        p.wait_for_timeout(350)
        p.screenshot(path=SHOTS / f"{name}.png")

    stage = page(viewport=dict(width=1280, height=800))
    stage.goto(url)
    shot(stage, "1-stage-start")
    stage.fill("#name", "Asha")
    stage.check("#ok")
    stage.click("#rec")
    stage.wait_for_selector("text=Recording. Say anything")
    stage.wait_for_timeout(1200)
    shot(stage, "2-stage-recording")
    stage.wait_for_selector("#links svg")
    shot(stage, "3-stage-links")
    to_family, to_owner = [a.get_attribute("href") for a in stage.query_selector_all("#links a")]
    family, owner = page(**PHONE), page(**PHONE)
    family.goto(to_family)
    owner.goto(to_owner)

    stage.click("#clone")
    family.wait_for_selector("text=Answer")
    shot(family, "4-family-ringing")
    family.click("text=Answer")
    family.wait_for_selector("text=may be cloned")
    shot(family, "5-family-held")
    shot(stage, "6-stage-held")
    owner.wait_for_selector("text=Is it you?")
    shot(owner, "7-owner-asked")
    owner.click("text=No, stop it")
    family.wait_for_selector("text=Stopped")
    shot(family, "8-family-stopped")

    stage.click("#real")
    family.click("text=Answer")
    owner.click("text=Yes, it is me")
    family.click("text=Ask for a live check")
    stage.wait_for_selector("#say:visible")
    words.said = stage.inner_text("#phrase")
    shot(stage, "9-stage-phrase")
    stage.click("#say")
    family.wait_for_selector("text=Released")
    shot(family, "10-family-released")

    stage.click("#end")
    family.wait_for_selector("text=Call ended")
    assert problems == []
