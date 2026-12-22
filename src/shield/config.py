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
