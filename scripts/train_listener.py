"""Train the voice detector: one linear layer on frozen XLS-R speech features.

uv run --with scikit-learn python scripts/train_listener.py features.npz [english.npz]

features.npz holds embeddings of real FLEURS speech and eight kinds of synthetic speech
(Hindi, Tamil, Telugu, seven phone codecs), cached during our earlier project, Pramaan.
Every Chatterbox clip is left out of training. english.npz comes from make_english_test.py.
"""
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
FALSE_ALARM_BUDGET = 0.02
HELD_OUT = "chatterbox"


def recording(z):
    """The source recording, so a clip and its clone never sit on both sides of a split."""
    return np.where(z["parent"] == "", z["clip_id"], z["parent"])


def fold(names, k=5):
    ids = {n: i % k for i, n in enumerate(np.random.default_rng(7).permutation(np.unique(names)))}
    return np.array([ids[n] for n in names])


def equal_error(score, y):
    cuts = np.sort(score)
    miss = np.array([(score[y == 1] < c).mean() for c in cuts])
    alarm = np.array([(score[y == 0] >= c).mean() for c in cuts])
    i = np.argmin(abs(miss - alarm))
    return float((miss[i] + alarm[i]) / 2)


def fit(x, y, kind):
    """Each kind of voice counts equally, so no single generator dominates."""
    mean, std = x.mean(0), x.std(0) + 1e-6
    _, group, count = np.unique(kind, return_inverse=True, return_counts=True)
    weight = 1.0 / count[group]
    weight *= len(weight) / weight.sum()
    m = LogisticRegression(C=0.02, max_iter=2000).fit((x - mean) / std, y, sample_weight=weight)
    w = m.coef_[0] / std
    return w.astype(np.float32), float(m.intercept_[0] - w @ mean)


def main():
    z = dict(np.load(sys.argv[1]))
    keep = (z["prefix_s"] >= 1.5) & (z["prefix_s"] <= 4)
    z = {k: v[keep] for k, v in z.items()}
    x, y, part, kind = z["X"], z["y"], fold(recording(z)), z["generator"]
    full = z["prefix_s"] == 4
    train = (part <= 2) & (kind != HELD_OUT)
    if train.sum() > 20000:
        train &= np.random.default_rng(0).random(len(train)) < 20000 / train.sum()
    w, b = fit(x[train], y[train], kind[train])
    s = x @ w + b
    alarm_at = float(np.quantile(s[(part == 3) & (y == 0) & full], 1 - FALSE_ALARM_BUDGET))
    test = (part == 4) & full
    out = dict(alarm_at=alarm_at, trained_on=int(train.sum()), indic={}, english={})
    for g in np.unique(kind[test]):
        m = test & (kind == g)
        out["indic"][str(g)] = dict(n=int(m.sum()), flagged=round(float((s[m] >= alarm_at).mean()), 4))
    m = test & np.isin(kind, ["none", HELD_OUT]) & (z["condition"] == "clean")
    out["unseen_cloner_equal_error"] = round(equal_error(s[m], y[m]), 4)
    if len(sys.argv) > 2:
        e = np.load(sys.argv[2])
        se = e["X"] @ w + b
        for name, label in (("genuine", 0), ("clone", 1)):
            m = e["y"] == label
            out["english"][name] = dict(n=int(m.sum()), flagged=round(float((se[m] >= alarm_at).mean()), 4))
        out["english"]["equal_error"] = round(equal_error(se, e["y"]), 4)
        out["english"]["speakers"] = int(len(np.unique(e["speaker"])))
    np.savez(ROOT / "models" / "head.npz", w=w, b=np.float32(b), alarm_at=np.float32(alarm_at))
    print(json.dumps(out, indent=1))
    (ROOT / "evidence" / "detector.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
