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

## Run it (Apple Silicon Mac)

```bash
uv run --extra mac shield
```

Open the laptop address it prints. Phones on the same Wi-Fi scan the two QR codes. The first start downloads the voice models.

## Test it

```bash
uv run pytest
```

The browser test plays the whole story on three screens in Google Chrome, using stand-in voice models. It proves the flow, not any detection.

## Status

- Working in tests: call, hold, owner's phone, live check, release, delete.
- Voice detector: not connected yet, so there is no cloned-voice warning in the real run.
- The live check confirms the words and the time. It does not prove who is speaking, which is why the owner's phone is also required.
- Voices are kept in memory only and dropped when the call ends. Cloning needs the person's consent.

## Credits

Voice cloning: Chatterbox Turbo through mlx-audio. Speech to text: Whisper small through mlx-whisper.
