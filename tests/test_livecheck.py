import pytest

from shield.config import CHECK_SECONDS
from shield.livecheck import LiveCheck
from shield.policy import Check


def make():
    return LiveCheck(issued_at=100.0, digits="4071", word="mango")


@pytest.mark.parametrize("said", ["4 0 7 1 mango", "Four, zero, seven, one. Mango!", "4071 mango",
                                  "four oh seven one mango"])
def test_right_words_pass_however_they_are_transcribed(said):
    assert make().answer(said, 104.0) is Check.PASSED


@pytest.mark.parametrize("said", ["", "4071", "mango", "4 0 7 2 mango", "1704 mango", "44071 mango",
                                  "please send fifty thousand rupees"])
def test_wrong_words_do_not_pass(said):
    assert make().answer(said, 104.0) is Check.NOT_STARTED


def test_one_slip_is_forgiven_two_are_not():
    c = make()
    c.answer("4 0 7 mango", 102.0)
    assert c.answer(c.phrase, 106.0) is Check.PASSED
    c = make()
    c.answer("no", 102.0)
    assert c.answer("no", 103.0) is Check.FAILED


def test_right_words_too_late_fail():
    assert make().answer("4071 mango", 100.0 + CHECK_SECONDS + 0.1) is Check.FAILED


def test_a_finished_check_cannot_be_reopened():
    c = make()
    c.answer("no", 101.0), c.answer("no", 102.0)
    assert c.answer("4071 mango", 103.0) is Check.FAILED


def test_phrases_differ_between_calls():
    assert len({LiveCheck(0.0).phrase for _ in range(50)}) > 45


def test_a_miss_gives_a_new_phrase_and_a_full_new_time_limit():
    c = LiveCheck(issued_at=0.0)
    first = c.phrase
    c.answer("wrong words", 10.0)
    assert c.state is Check.NOT_STARTED and c.phrase != first
    assert c.answer(first, 11.0) is Check.FAILED


def test_a_real_person_can_pass_on_the_second_try():
    c = LiveCheck(issued_at=0.0)
    c.answer("wrong words", 10.0)
    assert c.answer(c.phrase, 20.0) is Check.PASSED
