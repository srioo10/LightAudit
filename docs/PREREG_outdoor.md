# Pre-registration: outdoor photos

Written 12 Dec 2026, before any of the new photos is downloaded or audited. Code at commit `1b31176` is the
baseline. This file is append-only after its first commit: changes go in a dated section at the end.

## Question

On real, unedited outdoor photos in sun, does LightAudit stay quiet often enough to be useful, while still
catching objects pasted in from a photo lit from the other side? The README says no for the current code
(4 of 6 unedited car photos flagged). This test measures it on a bigger set, then measures a fix.

## Photo set

- Source: Wikimedia Commons, found by the fixed search queries in `tools/outdoor_set.py`. Licenses kept:
  CC0, public domain, CC BY, CC BY-SA (any version). Author, license and file page URL go into
  `data/outdoor/manifest.json` and `THIRD_PARTY.md`.
- Inclusion, judged by eye on contact sheets before any audit: a real photograph, outdoors, daylight with
  direct sun (visible cast shadows), the main subject is a car, a street scene or an object, no visible
  editing, collage, frame or text overlay. At most 3 photos per author. Target 80 photos, minimum 60.
- At the same time each photo gets a sun-side label read from its cast shadows: `L` (sun on the left of the
  frame), `R` (right) or `O` (other: behind the camera, against the camera, overhead or unclear).
- Images are not committed. The manifest stores URL and SHA-256; `python tools/outdoor_set.py fetch`
  downloads and checks them.

## Split

`python tools/outdoor_set.py split` (seed 2026): authors are shuffled and assigned whole, alternating between
calibration and test, so no photographer is in both. The split is committed with the manifest.

## Spliced photos

For every photo A with sun side `L` or `R` in a split, a source photo B is drawn (seed 2026) from the same
split, by a different author, with the opposite sun side. The pasted object is the largest SAM region of B
that is not auto-excluded, covers 2-15% of the image and does not touch the border. It is pasted into A at the
same relative position, unmirrored, with the existing feathered paste (`tools/make_real_splice.splice`). The
light difference is not known in degrees (no ground truth outdoors); it is known only to point to opposite
sides of the frame.

## Runs on the test split

| Run | Images | Mode | Counts as an alarm |
|---|---|---|---|
| R1 | unedited test photos | automatic (no marked area) | verdict SUSPICIOUS or CONFLICT |
| R2 | unedited test photos that have a splice | marked area = the paste mask, over A's own pixels | SUSPICIOUS or CONFLICT |
| R3 | spliced test photos | marked area = the paste mask | SUSPICIOUS or CONFLICT (= caught) |
| R4 | spliced test photos | automatic | SUSPICIOUS or CONFLICT (secondary, no bar) |

INSUFFICIENT is never an alarm and never a catch.

## Pass bar (all four, point estimates; 95% Wilson intervals reported next to them)

1. R1 false alarms <= 10%.
2. R2 false alarms <= 10%.
3. R3 caught >= 40%.
4. R1 INSUFFICIENT <= 50% (so that abstaining on everything cannot pass).

Also reported: SUSPICIOUS-only rates, and whether the flagged region in R3 is the marked area.

## Baseline

The same four runs with the code at `1b31176` (git worktree), same machine, same normal models
(whichever of DSINE / StableNormal / Depth Anything load; logged per photo). The fix is judged against the
pass bar, the baseline is reported beside it.

## Development rules

- Diagnosis and every change (code, thresholds, calibration) use the calibration split only.
- Test photos are downloaded with the rest but not opened, audited or looked at after the inclusion check.
- The test runs (baseline and fixed) happen once, after the fix is committed. Whatever comes out is reported in
  `docs/RESULT_outdoor.md` and the README, pass or fail.

## Amendment 1 (13 Dec 2026, before any new photo is audited)

Sun-side labelling from the contact sheets gave only 14 confident labels (10 `L`, 4 `R`) out of 79 included
photos, too few for a splice set built only from opposite-side pairs. Changed rule: **every** photo in a split is
a splice target. Its source is drawn (seed 2026) from a different photographer in the same split, taking
opposite-labelled sources first when both photos have an `L`/`R` label, otherwise any source; the first source in
that order with a usable object (same object rule as above) is used. Bar 3 (R3 caught >= 40%) applies to all
spliced test photos; the opposite-side subset is reported separately. This makes bar 3 harder, not easier: many
pairs will have similar light, which a lighting check cannot see. Two Commons credit strings of the same person
(Jim.henderson, Sandor Somkuti) count as one photographer.

## Amendment 2 (13 Dec 2026, after calibration work, before any test photo is audited)

Frozen for the test run: the code at the commit that adds this section. Real-photo changes, all chosen on the
calibration half only (`eval/outdoor_tune.py`, numbers in `docs/RESULT_outdoor.md`): sky regions are excluded
(smooth blue or plain-cloud regions at the top of the frame), the several-lights shadow test is off for real
photos, the KDE bandwidth for real photos is 22 deg (smallest of 14 / 18 / 20 / 22 / 24 that kept both
calibration false-alarm rates at or under 10%), and the marked-area panel alert level is 2.14 (90% conformal level
on the 40 clean calibration areas). Bars and runs are unchanged. On the calibration half this setting caught 0 of
40 splices, so bar 3 is expected to fail; the test is run anyway and reported as it comes out.
