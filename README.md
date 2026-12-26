# Shield

Someone calls your family in your voice and asks for ₹50,000. Shield holds the payment, asks you on your own phone, and releases the money only if you confirm it and pass a live check.

**The rule:** a suspicious voice can raise a warning, but a good voice is never enough to release a held payment.

| What happened | Payment |
|---|---|
| Any request of ₹5,000 or more | Held |
| The real person says "No, stop it" | Stopped |
| The live check is failed | Stopped |
| The real person confirms and the live check passes | Released |

Below ₹5,000 a payment goes through only when the voice detector gives no warning. With no detector installed it is held.

## Run it

**The full demo, on an Apple Silicon Mac.** It clones a consenting person's voice from a short recording.

```bash
uv run --extra mac shield
```

Open the laptop address it prints. Phones on the same Wi-Fi scan the two QR codes. The first start downloads the voice models.

**The hosted version, on any machine.** It never clones anyone. It plays one call in the cloner's own built-in voice, from `samples/sample_call.wav`. `scripts/make_sample_call.py` made it. We made three, all three raised the warning, and we kept the first.

```bash
uv run --extra hosted shield-hosted
```

Or `docker build -t shield . && docker run -p 7860:7860 shield`. `deploy/azure.sh` puts it on a small Azure server with HTTPS.

## Test it

```bash
uv run pytest
uv run --extra mac python scripts/check_app.py voice.wav
```

The first line runs the rules and plays the whole story on three screens in Google Chrome, with stand-in voice models. The second runs the same story against the real models and prints the times.

## What we measured

Full run with the real models on a MacBook Air M4 (`evidence/full_run.json`): the voice was cloned in 2.6 seconds, the warning came 1.7 seconds into the call, "No" stopped the payment, and a "Yes" released it only after the live check.

The detector (`evidence/BAR.md`, written before each test):

| Test | Genuine voices wrongly flagged | Clones flagged |
|---|---|---|
| First version, English | 196 of 256 | 62 of 62 |
| Shipped version, English speakers it never heard | 1 of 256 | 57 of 62 |
| Shipped version, other recordings on several devices | 5 of 8 | 7 of 9 |

**It is not reliable on everyday microphones yet.** It raises false warnings on real people, and it was trained on clones from the same cloner the demo uses. With that cloner left out of training it caught only 10 of 62. This is why the detector may hold a payment but never stop or release one: a real person who is wrongly flagged still gets through with their own phone and the live check.

## Limits

- The payment is simulated. No bank or UPI app is connected.
- Tested on recordings and over Wi-Fi, not on phone lines.
- The live check confirms the words and the time. It does not prove who is speaking, which is why the owner's phone is also required.
- Video is not checked.
- Voices are kept in memory only and dropped when the call ends. Cloning needs the person's consent.

## How it works

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## What is new here, and what is not

The app, the payment rule, the live check and this detector were written for AICUXORA from 23 December 2026. The detector's Hindi, Tamil and Telugu training features come from our earlier project, Pramaan (Smart India Hackathon 2026), and so does the lesson that a detector should not decide alone.

## Credits

- Voice cloning: Chatterbox Turbo through mlx-audio. Speech to text: Whisper through mlx-whisper and faster-whisper.
- Speech features: XLS-R 300m by Meta (Apache 2.0), first 5 layers.
- Speech data: LibriSpeech and FLEURS (CC BY 4.0). Part of the training data (IndicSynth, MMS) is for non-commercial research only, so `models/head.npz` is too.
