"""Add English speakers to the detector, scored only on speakers kept out of training and threshold setting.

python scripts/adapt_listener.py features.npz english.npz     (rules: evidence/BAR.md)
"""
import json
import sys

import numpy as np
from train_listener import FALSE_ALARM_BUDGET, HELD_OUT, ROOT, equal_error, fit, fold, recording

z = dict(np.load(sys.argv[1]))
keep = (z["prefix_s"] >= 1.5) & (z["prefix_s"] <= 4)
z = {k: v[keep] for k, v in z.items()}
part, full = fold(recording(z)), z["prefix_s"] == 4
train = (part <= 2) & (z["generator"] != HELD_OUT)
train &= np.random.default_rng(0).random(len(train)) < 20000 / train.sum()
old_x, old_y, old_kind = z["X"][train], z["y"][train], z["generator"][train]
quiet = z["X"][(part == 3) & (z["y"] == 0) & full]
test = (part == 4) & full
e = np.load(sys.argv[2])
ex, ey, group = e["X"], e["y"], fold(e["speaker"])


def model(learn, calibrate, with_clones):
    """The threshold keeps both languages' genuine speech inside the false alarm budget."""
    if not with_clones:
        learn = learn & (ey == 0)
    kind = np.concatenate([old_kind, np.where(ey[learn] == 1, "english_clone", "english_genuine")])
    w, b = fit(np.concatenate([old_x, ex[learn]]), np.concatenate([old_y, ey[learn]]), kind)
    lines = [np.quantile(g @ w + b, 1 - FALSE_ALARM_BUDGET) for g in (quiet, ex[calibrate & (ey == 0)])]
    return w, b, float(max(lines))


report = {}
for name, with_clones in (("cloner_unseen", False), ("cloner_seen", True)):
    margin = np.zeros(len(ey))
    for k in range(5):
        here = group == k
        calibrate = group == (k + 1) % 5
        w, b, at = model(~here & ~calibrate, calibrate, with_clones)
        margin[here] = ex[here] @ w + b - at
    report[name] = {label: dict(n=int((ey == v).sum()), flagged=round(float((margin[ey == v] >= 0).mean()), 4))
                    for label, v in (("genuine", 0), ("clone", 1))}
    report[name]["equal_error"] = round(equal_error(margin, ey), 4)
w, b, at = model(group != 0, group == 0, True)
score = z["X"][test] @ w + b
report["shipped_on_indic"] = {str(g): dict(n=int(m.sum()), flagged=round(float((score[m] >= at).mean()), 4))
                              for g in np.unique(z["generator"][test]) for m in [z["generator"][test] == g]}
report["speakers"] = int(len(np.unique(e["speaker"])))
np.savez(ROOT / "models" / "head.npz", w=w, b=np.float32(b), alarm_at=np.float32(at))
(ROOT / "evidence" / "detector.json").write_text(json.dumps(report, indent=1) + "\n")
print(json.dumps(report, indent=1))
