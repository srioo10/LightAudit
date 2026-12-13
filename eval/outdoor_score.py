"""Scores rows from eval/outdoor_run.py against the bars in docs/PREREG_outdoor.md.

    python eval/outdoor_score.py data/outdoor/runs/test_base.json [more.json ...]
"""
from __future__ import annotations

import json
import math
import sys

ALARM = ("SUSPICIOUS", "CONFLICT")


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def rate(rows, pred):
    k, n = sum(1 for r in rows if pred(r)), len(rows)
    lo, hi = wilson(k, n)
    return dict(k=k, n=n, rate=k / n if n else float("nan"), lo=lo, hi=hi)


def score(rows: list[dict]) -> dict:
    by = {r: [x for x in rows if x["run"] == r] for r in ("R1", "R2", "R3", "R4")}
    s = {
        "R1_false_alarm": rate(by["R1"], lambda r: r["verdict"] in ALARM),
        "R1_suspicious_only": rate(by["R1"], lambda r: r["verdict"] == "SUSPICIOUS"),
        "R1_insufficient": rate(by["R1"], lambda r: r["verdict"] == "INSUFFICIENT"),
        "R2_false_alarm": rate(by["R2"], lambda r: r["verdict"] in ALARM),
        "R3_caught": rate(by["R3"], lambda r: r["verdict"] in ALARM),
        "R3_caught_roi_flagged": rate(by["R3"], lambda r: r["roi_flagged"]),
        "R3_caught_opposite_side": rate([r for r in by["R3"] if r.get("opposite")], lambda r: r["verdict"] in ALARM),
        "R4_caught_auto": rate(by["R4"], lambda r: r["verdict"] in ALARM),
    }
    s["verdicts"] = {r: {v: sum(x["verdict"] == v for x in by[r]) for v in ("CONSISTENT", "SUSPICIOUS", "INSUFFICIENT", "CONFLICT")}
                     for r in by}
    s["pass"] = dict(bar1=s["R1_false_alarm"]["rate"] <= 0.10, bar2=s["R2_false_alarm"]["rate"] <= 0.10,
                     bar3=s["R3_caught"]["rate"] >= 0.40, bar4=s["R1_insufficient"]["rate"] <= 0.50)
    s["pass"]["all"] = all(s["pass"].values())
    return s


if __name__ == "__main__":
    for p in sys.argv[1:]:
        s = score(json.loads(open(p).read()))
        print(p)
        for k, v in s.items():
            if isinstance(v, dict) and "k" in v:
                print(f"  {k:26s} {v['k']:3d}/{v['n']:<3d} {100 * v['rate']:5.1f}%  [{100 * v['lo']:.0f}, {100 * v['hi']:.0f}]")
        print("  verdicts", s["verdicts"])
        print("  pass", s["pass"])
