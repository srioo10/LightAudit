# LightAudit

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

## Layout

```
lightaudit/   core library, CLI, server
viewer/       web app (static, Three.js)
bundles/      prebuilt demo cases
eval/         experiments
tests/        pytest suite
docs/         method, limitations, literature
```

## Limits

Needs one dominant light (outdoor sun works best). Overcast, indoor and flat scenes often return `INSUFFICIENT`.
A forger who re-lights the pasted region can pass. Details: [docs/LIMITATIONS.md](docs/LIMITATIONS.md).
