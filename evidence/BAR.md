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
