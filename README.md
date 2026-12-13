# LightAudit

[![test](https://github.com/srioo10/LightAudit/actions/workflows/test.yml/badge.svg)](https://github.com/srioo10/LightAudit/actions/workflows/test.yml)

Checks whether every part of a photo was lit by the same light. A pasted-in object or damage area usually wasn't.

**Live demo:** https://srioo10.github.io/LightAudit/ (demo cases only; upload and the live attack need the local server)

Verdicts: `CONSISTENT`, `SUSPICIOUS`, `INSUFFICIENT`, `CONFLICT`. A flag means "send for human review", never "this is fraud".

## Run locally

```bash
pip install -r requirements-core.txt
python -m lightaudit.cli serve        # open http://127.0.0.1:8000
```

Audit your own photo:

```bash
python -m lightaudit.cli audit --image photo.jpg --html
python -m lightaudit.cli audit --image photo.jpg --roi dent_mask.png   # check one marked area
```

Optional neural models (better surface normals): `pip install -r requirements-models.txt`.

## Results

Held-out test on the MIT Intrinsic Images objects (`eval/mit_panel.py`, `data/results/real_panel.json`): 10 objects calibrate the thresholds, 10 unseen objects are tested, 400 clean and 400 spliced panels.

| Setting | False alarms | Splices caught | Caught when the light is >80° off |
|---|---|---|---|
| alpha = 0.10 | 6.8% | 50% | 60% |
| alpha = 0.05 | 3.5% | 34% | 54% |

Bigger lighting mismatches are easier to catch.

**Outdoor photos: not ready.** Pre-registered test on 39 unedited Wikimedia photos and 39 photos with a pasted object
([PREREG](docs/PREREG_outdoor.md), [result](docs/RESULT_outdoor.md)):

| Outdoor test half | Bar | Before | After the outdoor fix |
|---|---|---|---|
| False alarms, whole photo | <= 10% | 76.9% | **0.0%** |
| False alarms, marked area | <= 10% | 92.3% | 12.8% |
| Pasted objects caught, marked area | >= 40% | 82.1% | 12.8% |
| Photos left INSUFFICIENT | <= 50% | 0.0% | 2.6% |

The fix (sky kept out of the vote, a shadow test that misread textured ground switched off, wider region estimates
for noisy real normals) stops the false alarms. It fails the test anyway: spliced photos are flagged no more often
than unedited ones, before or after. The old 82% "caught" was noise; it flagged 92% of the same photos unedited.

![Viewer on two outdoor photos: an unedited street car (observed, relit, residual), then a car-park photo with a pasted car that it misses](docs/outdoor_viewer.gif)

## Tests

```bash
pip install -r requirements-core.txt
python -m pytest                       # 72 tests
node viewer/tests/parity.test.mjs      # JS viewer matches the Python pipeline (506 checks)
```

Both run on every push.

## Layout

```
lightaudit/   core library, CLI, server
viewer/       web app (static, Three.js)
bundles/      prebuilt demo cases
eval/         experiments
tests/        pytest suite
docs/         method, limitations, literature (docs/dev: build log and spec)
```

## Limits

Needs one dominant light (outdoor sun works best). Overcast, indoor and flat scenes often return `INSUFFICIENT`.
A forger who re-lights the pasted region can pass. Details: [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

MIT licensed. Third-party code and photos: [THIRD_PARTY.md](THIRD_PARTY.md).
