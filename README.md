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

Bigger lighting mismatches are easier to catch. On real outdoor photos it is not ready yet: 4 of 6 unedited car photos were wrongly flagged (`docs/dev/BUILD_LOG.md`).

## Tests

```bash
pip install -r requirements-core.txt
python -m pytest                       # 69 tests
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
