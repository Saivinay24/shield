"""The one rule: a voice can raise suspicion, but it can never release money.

Pure functions, no I/O. The detector is allowed to be wrong in both directions:
a missed clone still meets the device question, and a real person wrongly flagged
still gets through by answering it.
"""
from dataclasses import dataclass
from enum import StrEnum

from .config import HOLD_FROM_RUPEES


class Voice(StrEnum):
    LISTENING = "listening"
    NO_WARNING = "no_warning"
    UNSURE = "unsure"
    LIKELY_CLONED = "likely_cloned"


class Device(StrEnum):
    NOT_ASKED = "not_asked"
    CONFIRMED = "confirmed"
    DENIED = "denied"


class Check(StrEnum):
    NOT_STARTED = "not_started"
    PASSED = "passed"
    FAILED = "failed"


class Payment(StrEnum):
    HELD = "held"
    RELEASED = "released"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class Evidence:
    amount_rupees: int
    voice: Voice = Voice.LISTENING
    device: Device = Device.NOT_ASKED
    check: Check = Check.NOT_STARTED


@dataclass(frozen=True)
class Decision:
    payment: Payment
    reason: str


def decide(e: Evidence) -> Decision:
    """Map the evidence to one payment state and one plain sentence for the user."""
    if e.amount_rupees <= 0:
        raise ValueError("amount must be positive")
    if e.device is Device.DENIED:
        return Decision(Payment.BLOCKED, "The real person says this is not them.")
    if e.check is Check.FAILED:
        return Decision(Payment.BLOCKED, "The caller could not complete the live check.")
    if e.device is Device.CONFIRMED and e.check is Check.PASSED:
        return Decision(Payment.RELEASED, "Confirmed on their own phone and by a live check.")
    if e.voice is Voice.LIKELY_CLONED:
        return Decision(Payment.HELD, "This voice may be cloned. Voice not verified.")
    if e.amount_rupees < HOLD_FROM_RUPEES and e.voice is Voice.NO_WARNING:
        return Decision(Payment.RELEASED, "Small amount and no warning.")
    return Decision(Payment.HELD, "Voice not verified yet.")
