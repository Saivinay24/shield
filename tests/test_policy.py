from itertools import product

import pytest

from shield.config import HOLD_FROM_RUPEES
from shield.policy import Check, Device, Evidence, Payment, Voice, decide

BIG, SMALL = 50_000, HOLD_FROM_RUPEES - 1


def test_no_voice_result_can_release_a_large_payment():
    for voice in Voice:
        assert decide(Evidence(BIG, voice)).payment is Payment.HELD


def test_large_payment_is_released_only_with_both_proofs():
    for voice, device, check in product(Voice, Device, Check):
        released = decide(Evidence(BIG, voice, device, check)).payment is Payment.RELEASED
        assert released == (device is Device.CONFIRMED and check is Check.PASSED)


def test_missed_clone_is_still_stopped_by_the_real_person():
    d = decide(Evidence(BIG, Voice.NO_WARNING, Device.DENIED, Check.PASSED))
    assert d.payment is Payment.BLOCKED


def test_real_person_wrongly_flagged_still_gets_through():
    d = decide(Evidence(BIG, Voice.LIKELY_CLONED, Device.CONFIRMED, Check.PASSED))
    assert d.payment is Payment.RELEASED


def test_small_ordinary_payment_is_not_interrupted():
    assert decide(Evidence(SMALL, Voice.NO_WARNING)).payment is Payment.RELEASED


@pytest.mark.parametrize("voice", [Voice.LIKELY_CLONED, Voice.UNSURE, Voice.LISTENING])
def test_small_payment_waits_when_the_voice_is_not_clear(voice):
    assert decide(Evidence(SMALL, voice)).payment is Payment.HELD


@pytest.mark.parametrize("amount", [0, -1])
def test_bad_amount_is_rejected(amount):
    with pytest.raises(ValueError):
        decide(Evidence(amount))
