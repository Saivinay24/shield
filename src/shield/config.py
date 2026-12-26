"""Every tunable, with the reason it has this value."""

# Below this amount a call with no warning is never interrupted. The brief says false
# alarms must not interrupt genuine payments, so small ordinary requests stay quiet.
HOLD_FROM_RUPEES = 5_000

# Four digits and one word: short enough to say in one breath, too many combinations
# to record in advance.
CHECK_DIGITS = 4

# Time to finish saying the phrase, counted from when it is shown.
CHECK_SECONDS = 12.0

# One slip (noise, a misheard digit) must not lock out the real person.
CHECK_ATTEMPTS = 2

# The listener needs this much speech before it may say anything. Our earlier work
# measured that decisions on shorter audio are mostly noise.
LISTEN_MIN_SECONDS = 1.5
LISTEN_HOP_SECONDS = 0.5
LISTEN_WINDOW_SECONDS = 4.0

# Between these two scores the listener says "unsure". 0.80 is the detector's alarm line,
# fixed on genuine speech at a 2% false alarm budget (evidence/BAR.md).
CLEAR_BELOW = 0.30
CLONED_ABOVE = 0.80

# The cloner refuses a reference of 5 seconds or less.
VOICE_MIN_SECONDS = 6.0
VOICE_MAX_SECONDS = 20.0

# A cloned voice is somebody's identity: it lives in memory only and is wiped on time.
CALL_LIFETIME_SECONDS = 15 * 60
MAX_CALLS = 50
