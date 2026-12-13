"""Diagnosis sheet for audited bundles (calibration split only): image with reliable regions (green), flagged
regions (red), and each reliable region's light angle off the consensus.

    python eval/outdoor_diag.py OUT.jpg BUNDLE_DIR [BUNDLE_DIR ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def panel(b: Path, w: int = 520) -> Image.Image:
    m = json.loads((b / "manifest.json").read_text())
    im = Image.open(b / "image.png").convert("RGB")
    lab = np.asarray(Image.open(b / "labels.png"))
    lab = lab[..., 0].astype(int) + 256 * lab[..., 1].astype(int) if lab.ndim == 3 else lab.astype(int)
    a = np.asarray(im).astype(np.float32) * 0.6
    f = m["fusion"]
    flagged = set(f.get("flagged") or [])
    d_txt = []
    for k, r in enumerate(m["regions"]):
        if r.get("kind") == "pseudo":
            continue
        mk = lab == r["id"]
        if not mk.any():
            continue
        if r["id"] in flagged:  # the manifest stores region ids
            a[mk] = a[mk] * 0.5 + np.array([255, 0, 0]) * 0.5
        elif r.get("reliable"):
            a[mk] = a[mk] * 0.6 + np.array([0, 255, 0]) * 0.4
        if r.get("reliable"):
            ys, xs = np.nonzero(mk)
            d_txt.append((int(xs.mean()), int(ys.mean()), f"{r['id']}:{(r.get('angle_deg') or 0):.0f}"))
    out = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(out)
    for x, y, t in d_txt:
        dr.text((x, y), t, fill="white")
    sh = f.get("shadow_levels") or {}
    soft = f.get("soft_light") or {}
    dr.rectangle([0, 0, out.width, 16], fill="black")
    dr.text((3, 2), f"{m['name']} {f['verdict']} S={f.get('S_img') or 0:.2f} nrel={f.get('n_reliable')} "
                    f"shadow={sh.get('value')} soft={soft.get('contrast')}"[:110], fill="yellow")
    out.thumbnail((w, w))
    return out


def main() -> None:
    ps = [panel(Path(b)) for b in sys.argv[2:]]
    cols = 3
    W, H = 520, max(p.height for p in ps)
    sheet = Image.new("RGB", (cols * W, ((len(ps) + cols - 1) // cols) * H), "white")
    for i, p in enumerate(ps):
        sheet.paste(p, ((i % cols) * W, (i // cols) * H))
    sheet.save(sys.argv[1], quality=85)


if __name__ == "__main__":
    main()
