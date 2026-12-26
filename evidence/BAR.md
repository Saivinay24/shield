# Detector bar, written 26 Dec 2026 before any score was seen

- **Test:** English speakers from LibriSpeech, each cloned with Chatterbox Turbo, the same cloner the demo uses. Neither the language nor this cloner is in the training data.
- **Threshold:** set on genuine training-side speech only, at a 2% false alarm budget. It is never moved after seeing the test.
- **Pass:** at most 2% of genuine clips flagged and at least 80% of clones flagged, on 4 second windows.
- **If it misses:** the number is published as it is. Any adapted version is reported separately, on speakers it never adapted on.

# Result of that test, 26 Dec 2026: missed

256 genuine clips and 62 clones from 26 speakers. Every clone was flagged (62 of 62), but so were 76.6% of the genuine clips. The bar allowed 2%. Saved in `detector_first.json`. The likely cause is language: the training speech was Hindi, Tamil and Telugu only.

# Bar for the adapted version, written before scoring it

- **Change:** the English clips join the training set. Nothing else about the model changes.
- **Test:** five rounds. In each, about a fifth of the speakers are kept out of both training and threshold setting, and only they are scored. All rounds are added up.
- **Two versions reported:** genuine English only (the demo's cloner stays unseen), and genuine English plus clones (the cloner has been seen, the speakers have not). The second one ships.
- **Pass:** the same, at most 2% of genuine clips flagged and at least 80% of clones.
- **Second check:** real microphone recordings from the team, never trained on. LibriSpeech began as MP3 audiobooks, so a pass there alone could be about the recording and not the voice.

# Result of the adapted version: passed on unseen speakers, failed the microphone check

Unseen speakers: 5 of 256 genuine clips flagged (1.95%), 62 of 62 clones flagged. With genuine English only, 7 of 62 clones were flagged, so most of the gain comes from having seen this cloner. Real microphone recordings from the team: most genuine ones were still flagged. Saved in `detector_adapted.json`.

# One last attempt, written before scoring it

- **Change:** every English clip, genuine and cloned alike, is also added once with a random room echo, microphone tone, noise and loudness. Same split by speaker. The clean clips alone are scored, as before.
- **Read-out:** the same five rounds, plus the same microphone recordings. This is the last version. Whatever it gives is what the README says.

# Result of the last attempt: this is what ships

Unseen speakers: 1 of 256 genuine clips flagged (0.4%), 57 of 62 clones flagged (91.9%). With genuine English only, 10 of 62 clones were flagged. Other recordings, never trained on (`recordings.jsonl`): 5 of 8 genuine ones raised a false warning, 7 of 9 cloned ones raised a warning. So the microphone check still fails, and the detector stays a warning only.
