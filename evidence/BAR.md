# Detector bar, written 26 Dec 2026 before any score was seen

- **Test:** English speakers from LibriSpeech, each cloned with Chatterbox Turbo, the same cloner the demo uses. Neither the language nor this cloner is in the training data.
- **Threshold:** set on genuine training-side speech only, at a 2% false alarm budget. It is never moved after seeing the test.
- **Pass:** at most 2% of genuine clips flagged and at least 80% of clones flagged, on 4 second windows.
- **If it misses:** the number is published as it is. Any adapted version is reported separately, on speakers it never adapted on.
