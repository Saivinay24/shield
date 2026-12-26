import numpy as np
import pytest
from fastapi.testclient import TestClient

from shield.engines import SAMPLE_RATE, to_pcm16
from shield.server import create_app


class FakeCloner:
    def speak(self, reference, text):
        return np.zeros(SAMPLE_RATE // 2, np.float32)


class FakeListener:
    value = 0.95

    def score(self, audio):
        return self.value


class FakeTranscriber:
    said = ""

    def text(self, audio):
        return self.said


VOICE = to_pcm16(np.zeros(8 * SAMPLE_RATE, np.float32))


@pytest.fixture
def world():
    now = [0.0]
    ears, words = FakeListener(), FakeTranscriber()
    web = TestClient(create_app(FakeCloner(), ears, words, clock=lambda: now[0]))
    c = web.post("/api/calls", json=dict(owner_name="Asha", amount_rupees=50_000)).json()
    t = dict(stage=c["token"], **c["links"])

    def do(role, method, path, **kw):
        return web.request(method, path, headers={"X-Call-Token": t[role]}, **kw)

    def state(role="stage"):
        with web.websocket_connect("/ws") as ws:
            ws.send_text(t[role])
            return ws.receive_json()
    return dict(do=do, state=state, now=now, ears=ears, words=words, web=web, t=t)


def call_with_clone(w):
    assert w["do"]("stage", "POST", "/api/voice?consent=true", content=VOICE).status_code == 200
    assert w["do"]("stage", "POST", "/api/ring", json=dict(speaker="clone")).status_code == 204
    assert w["do"]("family", "POST", "/api/answer").status_code == 204


def call_live(w):
    w["do"]("stage", "POST", "/api/ring", json=dict(speaker="live"))
    w["do"]("family", "POST", "/api/answer")
    return w["do"]("stage", "POST", "/api/live-audio", content=VOICE)


def test_no_cloning_without_consent(world):
    assert world["do"]("stage", "POST", "/api/voice", content=VOICE).status_code == 403
    assert not world["state"]()["has_clone"]


def test_clone_calls_real_person_denies_money_blocked(world):
    call_with_clone(world)
    assert world["state"]("family")["payment"] == "held"
    assert world["state"]("owner")["owner_asked"]
    world["do"]("owner", "POST", "/api/owner", json=dict(confirmed=False))
    assert world["state"]("family")["payment"] == "blocked"


def test_real_person_flagged_by_mistake_still_gets_the_money(world):
    assert call_live(world).status_code == 204
    assert world["state"]()["voice"] == "likely_cloned"
    world["do"]("owner", "POST", "/api/owner", json=dict(confirmed=True))
    assert world["state"]()["payment"] == "held"
    world["do"]("family", "POST", "/api/check")
    world["words"].said = world["state"]()["phrase"]
    r = world["do"]("stage", "POST", "/api/check/answer", content=VOICE)
    assert r.json()["check"] == "passed"
    assert world["state"]("family")["payment"] == "released"


def test_proof_from_one_call_does_not_carry_to_the_next(world):
    test_real_person_flagged_by_mistake_still_gets_the_money(world)
    call_with_clone(world)
    s = world["state"]()
    assert (s["payment"], s["device"], s["check"]) == ("held", "not_asked", "not_started")


def test_screens_cannot_act_for_each_other(world):
    call_with_clone(world)
    for role in ("stage", "family"):
        assert world["do"](role, "POST", "/api/owner", json=dict(confirmed=True)).status_code == 403
    assert "links" not in world["state"]("family")
    assert "phrase" not in world["state"]("owner")


def test_wrong_link_and_ended_call(world):
    bad = world["web"].post("/api/answer", headers={"X-Call-Token": "nope"})
    assert bad.status_code == 404
    world["do"]("stage", "DELETE", "/api/calls")
    assert world["do"]("family", "POST", "/api/answer").status_code == 404


def test_voices_are_wiped_after_fifteen_minutes(world):
    call_with_clone(world)
    world["now"][0] = 15 * 60 + 1
    assert world["do"]("family", "GET", "/api/call-audio").status_code == 404


def test_recording_limits(world):
    short = to_pcm16(np.zeros(SAMPLE_RATE, np.float32))
    assert world["do"]("stage", "POST", "/api/voice?consent=true", content=short).status_code == 422
    assert world["do"]("stage", "POST", "/api/voice?consent=true", content=VOICE * 3).status_code == 413
    assert world["do"]("stage", "POST", "/api/voice?consent=true", content=b"x" * 7).status_code == 422


def test_missing_model_says_so_instead_of_guessing():
    web = TestClient(create_app())
    c = web.post("/api/calls", json=dict(owner_name="Asha", amount_rupees=50_000)).json()
    r = web.post("/api/voice?consent=true", content=VOICE, headers={"X-Call-Token": c["token"]})
    assert r.status_code == 503
    assert web.get("/health").json()["engines"] == dict(cloner=False, listener=False, transcriber=False)


def test_qr_links_are_for_the_stage_only(world):
    page = world["do"]("stage", "GET", "/api/links").text
    assert page.count("<svg") == 2 and world["t"]["owner"] in page and world["t"]["stage"] not in page
    assert world["do"]("family", "GET", "/api/links").status_code == 403


def test_only_the_laptop_can_open_a_call_when_phones_share_the_wifi():
    new = dict(owner_name="Asha", amount_rupees=50000)
    app = create_app(stage_on_this_machine_only=True)
    assert TestClient(app, client=("192.168.1.9", 5000)).post("/api/calls", json=new).status_code == 403
    assert TestClient(app, client=("127.0.0.1", 5000)).post("/api/calls", json=new).status_code == 201


def test_sample_call_works_without_a_cloner_and_still_cannot_release_money():
    from fastapi.testclient import TestClient
    from shield.server import create_app
    web = TestClient(create_app(sample=np.zeros(32000, np.float32)))
    assert web.get("/health").json()["sample"] is True
    made = web.post("/api/sample").json()
    assert (made["owner_name"], made["amount_rupees"], made["payment"]) == ("Asha", 50_000, "held")
    stage, family = {"X-Call-Token": made["token"]}, {"X-Call-Token": made["links"]["family"]}
    assert web.post("/api/ring", json={"speaker": "clone"}, headers=stage).status_code == 204
    assert web.post("/api/answer", headers=family).status_code == 204
    assert len(web.get("/api/call-audio", headers=family).content) == 64000


def test_no_sample_means_no_sample_call():
    from fastapi.testclient import TestClient
    from shield.server import create_app
    assert TestClient(create_app()).post("/api/sample").status_code == 404
