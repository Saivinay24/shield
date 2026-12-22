"""One demo call: who is in it, what has been proven, and what each screen may see."""
import secrets
from dataclasses import dataclass, field
from enum import StrEnum

import numpy as np

from .config import (CALL_LIFETIME_SECONDS, CLEAR_BELOW, CLONED_ABOVE, LISTEN_MIN_SECONDS, MAX_CALLS)
from .livecheck import LiveCheck
from .policy import Check, Decision, Device, Evidence, Payment, Voice, decide


class Role(StrEnum):
    STAGE = "stage"    # the laptop that records and places the call
    FAMILY = "family"  # the phone that is asked for money
    OWNER = "owner"    # the real person's own phone


class CallError(ValueError):
    """The request does not fit the state of the call."""


def _token() -> str:
    return secrets.token_urlsafe(16)


@dataclass(eq=False)
class Call:
    owner_name: str
    amount_rupees: int
    created_at: float
    links: dict[Role, str] = field(default_factory=lambda: {r: _token() for r in Role})
    reference: np.ndarray | None = None
    clone: np.ndarray | None = None
    speaker: str | None = None
    ringing: bool = False
    answered: bool = False
    voice: Voice = Voice.LISTENING
    score: float | None = None
    device: Device = Device.NOT_ASKED
    owner_asked: bool = False
    check: LiveCheck | None = None

    def decision(self) -> Decision:
        state = self.check.state if self.check else Check.NOT_STARTED
        return decide(Evidence(self.amount_rupees, self.voice, self.device, state))

    def ring(self, speaker: str) -> None:
        """Start a fresh call. Nothing proven in an earlier call carries over."""
        if speaker not in ("clone", "live"):
            raise CallError("speaker must be clone or live")
        if speaker == "clone" and self.clone is None:
            raise CallError("record and clone a voice first")
        self.speaker, self.ringing, self.answered = speaker, True, False
        self.voice, self.score = Voice.LISTENING, None
        self.device, self.owner_asked, self.check = Device.NOT_ASKED, False, None

    def answer(self) -> None:
        if not self.ringing:
            raise CallError("nobody is calling")
        self.ringing, self.answered = False, True
        # Asked straight away, whatever the listener thinks: a missed clone must not
        # mean the real person is never told.
        self.owner_asked = True

    def heard(self, score: float, seconds: float) -> None:
        """Record a listener score. A cloned-voice warning stays for the whole call."""
        self.score = score
        if seconds < LISTEN_MIN_SECONDS or self.voice is Voice.LIKELY_CLONED:
            return
        if score >= CLONED_ABOVE:
            self.voice = Voice.LIKELY_CLONED
        elif score <= CLEAR_BELOW:
            self.voice = Voice.NO_WARNING
        else:
            self.voice = Voice.UNSURE

    def owner_says(self, confirmed: bool) -> None:
        if not self.owner_asked:
            raise CallError("there is nothing to confirm yet")
        if self.device is Device.NOT_ASKED:
            self.device = Device.CONFIRMED if confirmed else Device.DENIED

    def start_check(self, now: float) -> None:
        if not self.answered:
            raise CallError("answer the call first")
        if self.check is None:
            self.check = LiveCheck(issued_at=now)

    def view(self, role: Role) -> dict:
        """What one screen may know. Links to other screens go to the stage only."""
        d = self.decision()
        out = dict(role=role, owner_name=self.owner_name, amount_rupees=self.amount_rupees,
                   ringing=self.ringing, answered=self.answered, voice=self.voice,
                   payment=d.payment, reason=d.reason, owner_asked=self.owner_asked,
                   device=self.device, check=self.check.state if self.check else Check.NOT_STARTED,
                   phrase=self.check.phrase if self.check else None)
        if role is Role.OWNER:
            out.pop("phrase")
        if role is Role.STAGE:
            out |= dict(score=self.score, speaker=self.speaker, has_clone=self.clone is not None,
                        links={r: t for r, t in self.links.items() if r is not Role.STAGE})
        return out

    @property
    def settled(self) -> bool:
        return self.decision().payment is not Payment.HELD


class CallBook:
    """Calls in memory. Nothing is written to disk."""

    def __init__(self):
        self._calls: list[Call] = []

    def open(self, owner_name: str, amount_rupees: int, now: float) -> Call:
        self.expire(now)
        if len(self._calls) >= MAX_CALLS:
            raise CallError("too many calls are open, try again in a few minutes")
        call = Call(owner_name, amount_rupees, now)
        self._calls.append(call)
        return call

    def find(self, token: str, now: float) -> tuple[Call, Role] | None:
        self.expire(now)
        for call in self._calls:
            for role, known in call.links.items():
                if secrets.compare_digest(known.encode(), token.encode()):
                    return call, role
        return None

    def close(self, call: Call) -> None:
        call.reference = call.clone = None
        if call in self._calls:
            self._calls.remove(call)

    def expire(self, now: float) -> None:
        for call in [c for c in self._calls if now - c.created_at > CALL_LIFETIME_SECONDS]:
            self.close(call)
