"""Runs R1-R4 of docs/PREREG_outdoor.md on one split, with the code found at --code (default: this checkout).

    python eval/outdoor_run.py --split cal --out data/outdoor/runs/cal_now.json [--code /path/to/other/checkout]

Rows: one per (run, image) with the verdict and the numbers needed to explain it. Bundles go to a scratch folder.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def row(run: str, image: str, bundle: Path, extra: dict) -> dict:
    m = json.loads((bundle / "manifest.json").read_text())
    f = m["fusion"]
    regs = m["regions"]
    names = {r["id"]: r["name"] for r in regs}
    flagged = [names.get(k, str(k)) for k in f.get("flagged") or []]  # the manifest stores region ids
    return dict(run=run, image=image, verdict=f["verdict"], reason=f.get("reason"), S_img=f.get("S_img"),
                tau=f.get("tau"), n_reliable=f.get("n_reliable"), flagged=flagged,
                roi_flagged="ROI" in flagged, soft=f.get("soft_light"), shadow=f.get("shadow_levels"),
                panel_flagged=f.get("panel_flagged"), normals=m.get("normals_backend"), **extra)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--code", default=str(HERE))
    ap.add_argument("--runs", default="R1,R2,R3,R4")
    a = ap.parse_args()
    sys.path.insert(0, a.code)
    from lightaudit.cli import audit_image  # the code under test
    assert Path(sys.modules["lightaudit"].__file__).resolve().is_relative_to(Path(a.code).resolve()), "wrong code"
    D = HERE / "data" / "outdoor"
    man = [r for r in json.loads((D / "manifest.json").read_text()) if r["split"] == a.split]
    spl = json.loads((D / "splices" / f"splices_{a.split}.json").read_text()) if "R2" in a.runs or "R3" in a.runs or "R4" in a.runs else []
    out = Path(a.out)
    rows = json.loads(out.read_text()) if out.exists() else []
    done = {(r["run"], r["image"]) for r in rows}
    tmp = Path(tempfile.mkdtemp(prefix="outdoor_"))
    jobs = [("R1", r["id"], D / "img" / f"{r['id']}.jpg", None, {}) for r in man]
    for s in spl:
        p, m = D / "splices" / f"{s['name']}.png", D / "splices" / f"{s['name']}_mask.png"
        ex = dict(target=s["target"], source=s["source"], opposite=s["opposite"])
        jobs += [("R2", s["name"], D / "img" / f"{s['target']}.jpg", m, ex), ("R3", s["name"], p, m, ex),
                 ("R4", s["name"], p, None, ex)]
    for run, name, img, roi, ex in jobs:
        if run not in a.runs.split(",") or (run, name) in done:
            continue
        t = time.time()
        b = audit_image(img, name=f"{run}_{name}", roi=roi, root=tmp, progress=lambda m: None)
        rows.append(row(run, name, b, dict(ex, sec=round(time.time() - t, 1))))
        shutil.rmtree(b)  # bundles are ~4 MB each and the row keeps what the scoring needs
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rows, indent=1))
        print(run, name, rows[-1]["verdict"], rows[-1]["sec"], flush=True)


if __name__ == "__main__":
    main()
