"""Live check: say a phrase nobody could have recorded in advance.

It verifies the words and the time taken. It does not judge the voice, so the answer
stays meaningful when the detector is unsure.
"""
import re
import secrets
from dataclasses import dataclass, field

from .config import CHECK_ATTEMPTS, CHECK_DIGITS, CHECK_SECONDS
from .policy import Check

WORDS = ("river", "window", "mango", "garden", "candle", "monkey", "silver", "orange",
         "pencil", "tiger", "yellow", "market", "button", "island", "carpet", "thunder")
DIGIT_WORDS = {"zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4",
               "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9"}


def _normalise(text: str) -> tuple[str, set[str]]:
    """Split a transcript into its digit string and its other words."""
    digits, words = "", set()
    for token in re.findall(r"[a-z]+|\d", text.lower()):
        if token.isdigit():
            digits += token
        elif token in DIGIT_WORDS:
            digits += DIGIT_WORDS[token]
        else:
            words.add(token)
    return digits, words


def _new_digits() -> str:
    return "".join(str(secrets.randbelow(10)) for _ in range(CHECK_DIGITS))


@dataclass
class LiveCheck:
    issued_at: float
    digits: str = field(default_factory=_new_digits)
    word: str = field(default_factory=lambda: secrets.choice(WORDS))
    attempts_left: int = CHECK_ATTEMPTS
    state: Check = Check.NOT_STARTED

    @property
    def phrase(self) -> str:
        return f"{' '.join(self.digits)} {self.word}"

    def answer(self, transcript: str, now: float) -> Check:
        """Score one attempt. A miss gets a new phrase with its own time. Finished checks do not change."""
        if self.state is not Check.NOT_STARTED:
            return self.state
        digits, words = _normalise(transcript)
        if now - self.issued_at > CHECK_SECONDS:
            self.state = Check.FAILED
        elif digits == self.digits and self.word in words:
            self.state = Check.PASSED
        else:
            self.attempts_left -= 1
            if self.attempts_left <= 0:
                self.state = Check.FAILED
            else:
                self.digits, self.word, self.issued_at = _new_digits(), secrets.choice(WORDS), now
        return self.state
