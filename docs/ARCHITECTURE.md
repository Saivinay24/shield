# How Shield works

```mermaid
flowchart LR
  subgraph Stage["Laptop: the caller"]
    V[6 to 20 s of a consenting voice] --> C[Chatterbox Turbo<br/>clones it on this machine]
  end
  C --> CALL[Call with a ₹50,000 request]
  CALL --> F[Family phone<br/>hears the call, sees the payment]
  CALL --> D[Voice detector<br/>4 s window, every 0.5 s]
  D -- "may be cloned: warning only" --> P{Payment rule}
  O[Owner's own phone<br/>Is it you?] -- yes / no --> P
  L[Live check<br/>new phrase, 12 s, Whisper] -- pass / fail --> P
  P -- "owner says no, or check failed" --> B[Stopped]
  P -- "owner says yes and check passed" --> R[Released]
  P -- otherwise --> H[Held]
```

## Parts

| Part | File | What it does |
|---|---|---|
| Payment rule | `src/shield/policy.py` | Pure function. Turns the evidence into held, stopped or released, with one plain sentence. |
| Call | `src/shield/calls.py` | One call in memory. Separate secret links for the stage, the family and the owner. |
| Detector | `src/shield/listener.py` | First 5 layers of XLS-R 300m plus one trained logistic layer, run with ONNX on the CPU. |
| Live check | `src/shield/livecheck.py` | Four digits and a word, never repeated, 12 seconds, two tries. |
| Cloner, speech to text | `src/shield/mac.py` | Chatterbox Turbo and Whisper small on Apple Silicon. |
| Hosted version | `src/shield/portable.py`, `Dockerfile` | A call in the cloner's built-in voice, the same detector, Whisper base on the CPU. No cloning. |
| Server | `src/shield/server.py` | FastAPI and one WebSocket per screen. |

## Why the rule is built this way

- A detector is wrong sometimes, in both directions. So a warning can only hold money, and a clean result can never release a held payment.
- The two things that release money do not depend on how the voice sounds: the owner's own phone, and words that did not exist until that second.
- On everyday microphones the detector still raises false warnings (5 of 8 recordings). The rule above is what keeps that from blocking a real person.
- Voices stay in memory and are dropped when the call ends, or after 15 minutes.
