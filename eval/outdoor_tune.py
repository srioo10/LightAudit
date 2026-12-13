"""Calibration-split search over the real-photo settings (docs/PREREG_outdoor.md, development rules).

Re-audits the calibration photos and splices with cached normals / SAM regions under each setting and prints the
R1-R4 numbers. Never reads the test split.

    python eval/outdoor_tune.py 'kde_h=14' 'kde_h=30,tau_img=5' ...
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lightaudit.config as C  # noqa: E402
from lightaudit.cli import audit_image  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from outdoor_score import score  # noqa: E402

D = Path(__file__).resolve().parent.parent / "data" / "outdoor"
BASE = C.real_panel


def run(setting: dict, tmp: Path) -> list[dict]:
    C.real_panel = lambda cfg: replace(BASE(cfg), **setting)  # audit_image imports it at call time
    rows0 = json.loads((D / "runs" / "cal_base.json").read_text())
    done = {r["image"] for r in rows0 if r["run"] in ("R1", "R3")}  # cached inputs only
    man = [r for r in json.loads((D / "manifest.json").read_text()) if r["split"] == "cal" and r["id"] in done]
    sp = D / "splices" / "splices_cal.json"
    spl = [s for s in json.loads(sp.read_text()) if s["name"] in done] if sp.exists() else []
    jobs = [("R1", r["id"], D / "img" / f"{r['id']}.jpg", None, {}) for r in man]
    for s in spl:
        p, m = D / "splices" / f"{s['name']}.png", D / "splices" / f"{s['name']}_mask.png"
        ex = dict(opposite=s["opposite"])
        jobs += [("R2", s["name"], D / "img" / f"{s['target']}.jpg", m, ex), ("R3", s["name"], p, m, ex),
                 ("R4", s["name"], p, None, ex)]
    rows = []
    for run_, name, img, roi, ex in jobs:
        # stablenormal never loads here (no diffusers) and retrying it costs seconds per photo; same normals either way
        b = audit_image(img, name=f"{run_}_{name}", roi=roi, root=tmp, progress=lambda m: None, normals="dsine,depth_anything")
        f = json.loads((b / "manifest.json").read_text())["fusion"]
        regs = json.loads((b / "manifest.json").read_text())["regions"]
        fl = [{r["id"]: r["name"] for r in regs}.get(k, str(k)) for k in f.get("flagged") or []]
        rows.append(dict(run=run_, image=name, verdict=f["verdict"], roi_flagged="ROI" in fl, S_img=f.get("S_img"),
                         n_reliable=f.get("n_reliable"), reason=f.get("reason"), **ex))
        shutil.rmtree(b)
    return rows


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="tune_"))
    out = D / "runs" / "tune.json"
    log = json.loads(out.read_text()) if out.exists() else []
    for arg in sys.argv[1:]:
        setting = {k: float(v) for k, v in (kv.split("=") for kv in arg.split(",") if kv)}
        rows = run(setting, tmp)
        s = score(rows)
        log.append(dict(setting=setting, score=s, rows=rows))
        out.write_text(json.dumps(log, indent=1))
        g = lambda k: f"{s[k]['k']}/{s[k]['n']}"  # noqa: E731
        print(arg or "(fix only)", "| R1 FA", g("R1_false_alarm"), "INS", g("R1_insufficient"), "| R2 FA", g("R2_false_alarm"),
              "| R3 caught", g("R3_caught"), "opp", g("R3_caught_opposite_side"), "| R4", g("R4_caught_auto"), flush=True)


if __name__ == "__main__":
    main()
