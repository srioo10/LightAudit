"""Outdoor photo set from Wikimedia Commons (docs/PREREG_outdoor.md).

    python tools/outdoor_set.py search          # candidates -> data/outdoor/candidates.json + img/, contact sheets
    python tools/outdoor_set.py manifest PICKS  # PICKS: lines "<candidate no> <L|R|O>" -> manifest.json
    python tools/outdoor_set.py fetch           # download manifest photos, check SHA-256
    python tools/outdoor_set.py split           # seeded, whole authors -> split in manifest.json
    python tools/outdoor_set.py splices SPLIT   # paste objects between photos of one split -> data/outdoor/splices/
    python tools/outdoor_set.py credits         # credit table for THIRD_PARTY.md

Images stay out of git; the manifest (URL, hash, author, license) is committed.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "outdoor"
IMG = D / "img"
MAN = D / "manifest.json"
SEED = 2026
UA = {"User-Agent": "lightaudit-research/1.0 (outdoor test set)"}
QUERIES = ["parked car sunny day", "car parked street sunlight shadow", "car park sunshine", "classic car sunny",
           "street scene sunny day shadows", "parked bicycle sunny shadow", "park bench sunlight shadow",
           "fire hydrant sunny", "parked motorcycle sunny", "van parked sunny street",
           # second round (first round gave too few distinct authors)
           "car parked in the sun", "taxi street sunny", "food truck sunny", "pickup truck parked sunny",
           "tractor sunny", "street parking sunny afternoon", "suburban street car sunny", "scooter parked sunny",
           "postbox sunny", "telephone box sunny", "car show sunny", "parked car shadow pavement"]
LICENSE_OK = re.compile(r"^(CC0|Public domain|PD|CC BY(-SA)? [0-9.]+)", re.I)


def person(author: str) -> str:
    """Same photographer under two Commons credit strings counts once (cap and split)."""
    a = author.lower()
    return next((k for k in ("jim.henderson", "sandor somkuti") if k in a), a)


def _get(url: str, tries: int = 4) -> bytes:
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))
    return b""


def _text(meta: dict, key: str) -> str:
    v = meta.get(key, {}).get("value", "")
    return html.unescape(re.sub(r"<[^>]+>", "", str(v))).strip()


def search(per_query: int = 40) -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    old = D / "candidates.json"  # appends: earlier candidate numbers stay valid
    cands = json.loads(old.read_text()) if old.exists() else []
    seen, done = {c["title"] for c in cands}, {c["query"] for c in cands}
    for q in QUERIES:
        if q in done:
            continue
        p = dict(action="query", format="json", generator="search", gsrnamespace=6, gsrlimit=per_query,
                 gsrsearch=f"{q} filetype:bitmap", prop="imageinfo", iiprop="url|extmetadata|size|mime|sha1",
                 iiurlwidth=1280)
        pages = json.loads(_get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p)))
        for pg in sorted(pages.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 0)):
            ii = (pg.get("imageinfo") or [{}])[0]
            m = ii.get("extmetadata", {})
            lic = _text(m, "LicenseShortName")
            if pg["title"] in seen or ii.get("mime") != "image/jpeg" or not LICENSE_OK.match(lic):
                continue
            if min(ii.get("width", 0), ii.get("height", 0)) < 700:
                continue
            seen.add(pg["title"])
            cands.append(dict(title=pg["title"], page=ii.get("descriptionurl"), url=ii.get("thumburl"),
                              author=_text(m, "Artist")[:120] or "unknown", license=lic,
                              license_url=_text(m, "LicenseUrl"), query=q))
    for i, c in enumerate(cands):
        c["no"] = i
        f = IMG / f"cand_{i:03d}.jpg"
        if not f.exists():
            f.write_bytes(_get(c["url"]))
            time.sleep(0.3)
    (D / "candidates.json").write_text(json.dumps(cands, indent=1))
    sheets(cands)
    print(len(cands), "candidates")


def sheets(cands, per: int = 20) -> None:
    from PIL import Image, ImageDraw
    out = D / "sheets"
    out.mkdir(exist_ok=True)
    for s in range(0, len(cands), per):
        sheet = Image.new("RGB", (5 * 320, 4 * 240), "white")
        for j, c in enumerate(cands[s:s + per]):
            im = Image.open(IMG / f"cand_{c['no']:03d}.jpg").convert("RGB")
            im.thumbnail((316, 216))
            x, y = (j % 5) * 320, (j // 5) * 240
            sheet.paste(im, (x + 2, y + 2))
            ImageDraw.Draw(sheet).text((x + 4, y + 220), f"{c['no']}", fill="red")
        sheet.save(out / f"sheet_{s // per:02d}.jpg", quality=85)


def manifest(picks_path: str) -> None:
    cands = {c["no"]: c for c in json.loads((D / "candidates.json").read_text())}
    rows, per_author = [], {}
    for line in Path(picks_path).read_text().split("\n"):
        if not line.strip() or line.startswith("#"):
            continue
        no, side = line.split()[:2]
        c = dict(cands[int(no)])
        k = person(c["author"])
        if per_author.get(k, 0) >= 3:  # prereg: at most 3 photos per author
            continue
        per_author[k] = per_author.get(k, 0) + 1
        data = (IMG / f"cand_{c['no']:03d}.jpg").read_bytes()
        rows.append(dict(id=f"od{len(rows):03d}", sun=side, sha256=hashlib.sha256(data).hexdigest(),
                         **{k: c[k] for k in ("title", "page", "url", "author", "license", "license_url")}))
    MAN.write_text(json.dumps(rows, indent=1))
    print(len(rows), "photos in the manifest")


def photo(r: dict) -> Path:
    return IMG / f"{r['id']}.jpg"


def fetch() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    bad = 0
    for r in json.loads(MAN.read_text()):
        f = photo(r)
        if not f.exists():
            f.write_bytes(_get(r["url"]))
            time.sleep(0.3)
        if hashlib.sha256(f.read_bytes()).hexdigest() != r["sha256"]:
            bad += 1
            print("hash differs (Commons may have re-rendered the thumbnail):", r["id"], r["title"])
    print("fetched; hash mismatches:", bad)


def split() -> None:
    rows = json.loads(MAN.read_text())
    authors = sorted({person(r["author"]) for r in rows})
    np.random.default_rng(SEED).shuffle(authors)
    side = {a: ("cal", "test")[i % 2] for i, a in enumerate(authors)}
    for r in rows:
        r["split"] = side[person(r["author"])]
    MAN.write_text(json.dumps(rows, indent=1))
    for s in ("cal", "test"):
        sel = [r for r in rows if r["split"] == s]
        print(s, len(sel), "photos,", len({person(r["author"]) for r in sel}), "authors, sun", {k: sum(r["sun"] == k for r in sel) for k in "LRO"})


def paste_object(B: np.ndarray, labels: np.ndarray, meta: list) -> np.ndarray | None:
    """Prereg rule: largest non-excluded SAM region of B covering 2-15% of the image, not touching the border."""
    H, W = labels.shape
    best = None
    for m in meta:
        if m.get("excluded"):
            continue
        mk = labels == m["id"]
        a = mk.sum() / (H * W)
        if not 0.02 <= a <= 0.15 or mk[0].any() or mk[-1].any() or mk[:, 0].any() or mk[:, -1].any():
            continue
        if best is None or mk.sum() > best.sum():
            best = mk
    return best


def splices(split_name: str) -> None:
    sys.path.insert(0, str(ROOT))
    from lightaudit.config import Config
    from lightaudit.imageio import load_rgb, save_png
    from lightaudit.normals import sam_regions
    from lightaudit.regions import auto_exclude
    from tools.make_real_splice import splice
    cfg = Config()
    rows = [r for r in json.loads(MAN.read_text()) if r["split"] == split_name]
    rng = np.random.default_rng(SEED)
    out = D / "splices"
    out.mkdir(exist_ok=True)
    log = []
    for a in rows:
        # prereg amendment 1: every photo is a target; opposite-labelled sources first, then the rest
        pool = [b for b in rows if person(b["author"]) != person(a["author"])]
        pool = [pool[i] for i in rng.permutation(len(pool))]
        opp = lambda b: a["sun"] in "LR" and b["sun"] in "LR" and b["sun"] != a["sun"]  # noqa: E731
        for b in sorted(pool, key=lambda b: not opp(b)):  # stable: seeded order within each group
            B = load_rgb(photo(b), cfg.max_side)
            labels, meta = sam_regions(B, cfg)
            mk = paste_object(B, labels, auto_exclude(B, labels, meta, cfg))
            if mk is None:
                continue
            A = load_rgb(photo(a), cfg.max_side)
            ys, xs = np.nonzero(mk)
            cy, cx = (ys.min() + ys.max()) / 2 / B.shape[0], (xs.min() + xs.max()) / 2 / B.shape[1]
            h, w = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
            img, full = splice(A, B, mk, at=(cx * A.shape[1] - w / 2, cy * A.shape[0] - h / 2))
            name = f"{a['id']}_from_{b['id']}"
            save_png(out / f"{name}.png", img)
            save_png(out / f"{name}_mask.png", (full * 255).astype(np.uint8))
            log.append(dict(name=name, target=a["id"], source=b["id"], opposite=bool(opp(b)), area=float(full.mean())))
            break
    (out / f"splices_{split_name}.json").write_text(json.dumps(log, indent=1))
    print(len(log), "splices for", split_name)


def credits() -> str:
    """Markdown credit table for THIRD_PARTY.md."""
    out = ["| id | split | File page | Author | License |", "|---|---|---|---|---|"]
    for r in json.loads(MAN.read_text()):
        a = r["author"].replace("|", "/").replace("\n", " ")
        out.append(f"| {r['id']} | {r['split']} | [{r['title'][5:]}]({r['page']}) | {a} | {r['license']} |")
    return "\n".join(out)


if __name__ == "__main__":
    cmd = sys.argv[1]
    {"search": lambda: search(), "manifest": lambda: manifest(sys.argv[2]), "fetch": fetch, "split": split,
     "splices": lambda: splices(sys.argv[2]),
     "credits": lambda: print(credits())}[cmd]()
