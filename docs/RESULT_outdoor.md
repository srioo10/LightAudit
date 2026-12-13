# Result: outdoor photos

Pre-registration: [PREREG_outdoor.md](PREREG_outdoor.md) (commit `14e2bbe`, amendments in `dcde7fd` and `ee0cde1`).
Test run: once, 13 Dec 2026, code at `ee0cde1` against the baseline at `1b31176`, same machine and models
(DSINE + Depth Anything; StableNormal did not load). Rows: `data/outdoor/runs/`. Score them with
`python eval/outdoor_score.py data/outdoor/runs/test_fixed.json`.

## Verdict: fail

The fix gets rid of the false alarms on unedited photos with no marked area. It does not catch pasted objects.
On the test half it flags spliced photos exactly as often as the same photos unedited, so outdoors the lighting
check is still not a working detector.

| Test half (39 photos, 39 splices) | Bar | Baseline `1b31176` | Fixed `ee0cde1` |
|---|---|---|---|
| R1 false alarms, no marked area | <= 10% | 76.9% (30/39) | **0.0% (0/39)**, pass |
| R2 false alarms, marked area on the unedited photo | <= 10% | 92.3% (36/39) | 12.8% (5/39), fail |
| R3 splices caught, marked area | >= 40% | 82.1% (32/39) | 12.8% (5/39), fail |
| R1 INSUFFICIENT | <= 50% | 0.0% (0/39) | 2.6% (1/39), pass |
| R3 caught with the marked area itself flagged | (reported) | 7.7% (3/39) | 10.3% (4/39) |
| R4 splices caught, no marked area | (reported) | 74.4% (29/39) | 7.7% (3/39) |
| R3 caught, sun on opposite sides (hand labels) | (reported) | 2/3 | 0/3 |

95% Wilson intervals are in the score output; with 39 photos each rate is roughly +-10 points.

The baseline's 82% catch rate is not detection. It flags 92% of the same photos unedited with the same marked
area, so its alarms come from the photo, not from the paste. After the fix both numbers are 12.8%.

## The set

79 unedited daylight photos from Wikimedia Commons (CC0, public domain, CC BY, CC BY-SA; credits in
`THIRD_PARTY.md`): parked and classic cars, taxis, street scenes, trains, a tractor, bicycles, a postbox, a food
truck. Picked by eye from 395 search results before any audit; at most 3 per photographer. A seeded split by
photographer gave 40 calibration photos (28 photographers) and 39 test photos (28 others). Every photo got one
splice: the largest suitable SAM object of a photo by another photographer, pasted at the same relative position
(40 + 39 splices). Only 14 photos had a confident sun-side label, so only 9 calibration and 3 test splices are
known to have the sun on opposite sides (amendment 1).

## What caused the false alarms (calibration half only)

Baseline on the calibration half: 72.5% false alarms without a marked area, 80% with one.

1. **The several-lights shadow test fired on ordinary ground.** 24 of 40 unedited photos came out CONFLICT,
   "cast shadows show more than one darkness level". The test assumes evenly coloured ground. Real asphalt,
   paving and markings scored 0.6-0.88 against a threshold of 0.29 set on synthetic scenes. It measures paint and
   texture here, not lights. It is now off for real photos.
2. **Clear sky voted on the light.** The old sky rule only caught bright, flat, near-white sky. Blue sky and
   cloud passed as a reliable region, often the largest one in the photo. A smooth sky gradient with predicted
   "normals" gives a confident, wrong light, which then outvoted the real surfaces and got a real object flagged.
   A new rule drops smooth blue or plain-cloud regions near the top of the frame: sky is excluded in 25 of 40
   calibration photos now, against 8 before.
3. **Region estimates were overconfident.** The kernel width of each region's light estimate (14 deg) was set on
   synthetic scenes with 8 deg normal noise. Predicted normals on real photos are much worse, and a real photo
   has 10-30 reliable regions where a synthetic scene has 3-6. So on unedited photos the worst region's
   disagreement was often at the score's ceiling (6.9). Real photos now use 22 deg, the smallest width that kept
   both calibration false-alarm rates at 10% or less (14 / 18 / 20 / 22 / 24 deg tried, `eval/outdoor_tune.py`).
4. **The marked-area panel test used thresholds from indoor objects.** It flagged 13 of 40 clean marked areas.
   Its level for real photos is now 2.14, the 90% level on the 40 clean calibration areas.

Calibration half, before and after (the after numbers were tuned on these photos, so they are optimistic):

| Calibration half | Baseline | Fixed |
|---|---|---|
| R1 false alarms | 72.5% (29/40) | 0.0% (0/40) |
| R2 false alarms | 80.0% (32/40) | 10.0% (4/40) |
| R3 caught | 72.5% (29/40) | 0.0% (0/40) |
| R1 INSUFFICIENT | 5.0% (2/40) | 12.5% (5/40) |

Steps 1 and 2 alone brought calibration false alarms to 35% without a marked area and 68% with one, while
catching 43% of splices. That catch rate also sat below the false-alarm rate.

## Why it still does not catch splices

On the calibration half the marked area's direction score separated spliced from unedited areas with an AUC of
0.55, close to chance. The panel score was 0.14, reversed: on a splice SAM outlines the pasted object as its own
region, so the panel test finds no surrounding panel to compare with. With normals predicted from one photo the
per-region light estimates are too noisy to tell a pasted object's light from the scene's. Many pairs probably
also had similar light, since the sun side was known for only 12 of 79 photos. The method needs better
geometry, for example a normal model that works on outdoor scenes or a user-marked reference surface, before it
can be a detector on real photos.

## What is not verified

- Sun-side labels and photo inclusion were judged by eye from thumbnails by one person.
- The test run was restarted once part-way through R1, to lower CPU threads after the laptop hit 96 C. Finished
  rows were kept and nothing was changed in between. Baseline verdicts showed in the run log as it went; the
  fixed code was already committed and frozen.
- Normals come from DSINE + Depth Anything only. StableNormal and Marigold did not run.
