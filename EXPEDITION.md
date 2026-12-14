# Expedition · what the mountain can hide

![Terrain illustration looking toward the Po plain from the model Traversette high point](expedition.jpg)

Run `python3 serve.py`, then visit `http://127.0.0.1:8218/expedition.html`. Drag the panorama or use arrow keys. Pick a numbered target to centre it and inspect the profile. The indicator projects the **direction** of a ground point even when a ridge hides it. Numbers in the viewer start at 1; array indices in the data start at 0.

## A small change in position

On modern GLO-30 terrain at the [original pilot](VISIBILITY.md) Traversette observer, points **5 and 6** clear the modelled surface. From 25 m to the west the same test gives **zero**. The two directions are about 1.59° apart; that does not make the entire intervening sector visible. For point 13 the maximum obstruction is less than a metre, a distinction far finer than these data justify. We show the geometric outcome, not confidence in the physical result.

After seeing the pilot, we moved the observer around its full-precision centre in 25 m steps in projected east and north, resampling ground elevation each time and preserving all 33 target coordinates. Each cell counts clear lines out of 33. These positions are not a walkability assessment, a probability distribution or independent observations.

| North offset / east offset (m) | −50 | −25 | 0 | +25 | +50 |
|---|---:|---:|---:|---:|---:|
| +50 | 0 | 0 | 2 | 2 | 1 |
| +25 | 0 | 0 | 2 | 2 | 1 |
| 0 | 0 | 0 | **2** | 2 | 0 |
| −25 | 0 | 3 | 4 | 2 | 0 |
| −50 | 4 | 5 | 3 | 2 | 0 |

Ten of 25 positions have no clear lines. The largest count, five, is exploratory: we did not conduct an equivalent search at the other passes. This test illustrates the risk of choosing a convenient viewpoint after seeing the results.

## Where the observer stands

The [two English accounts](TEXTS.md) place the episode differently. Polybius 3.53–54 describes the camp, the assembly and a descent starting the next day without locating the assembly at a precise summit. Livy 21.35 describes movement at daybreak and a halt on an eminence without giving the distance between them. Neither requires a 1 km walk. The six stations on each path are our experiment, not days or events assigned to coordinates.

We use four different local path segments. The two Traversette approaches share a final segment, as do the two Montgenèvre approaches. A station is either the highest sampled point on that path in the first terrain grid, or one of five points spaced at 1 km along the route after it. On the Clapier model path, even the last station still precedes the mapped pass node. Heights in the expedition come from the second terrain model; the atlas profile uses the first. They can disagree.

## Illustration versus measurement

- [panorama.py](panorama.py) uses the [pinned GLO-30 tiles](copernicus.json). For display, regrid to a 25 m projected mesh. The camera is 1.7 m above the native surface. Align the mesh at the camera by tapering its height difference to zero within 150 m. This visual correction never enters the sightline test.
- Each illustrated panorama covers 180° horizontally and +40° to −50° vertically at 18 pixels per degree. The centre bearing points toward the grid centre, not an ancient place identification. Sample outward up to 105 km or the available grid edge. The first terrain intersection at each angular pixel determines its colour. The sky, rock and vegetation palette, lighting, grain and atmospheric haze are illustrative. The images do not recover historical conditions or show actual snow, buildings, vegetation or the army. A coarse foreground can look unusually smooth.
- Separately recompute all 24 × 33 lines against the native GLO-30 surface at ≤10 m steps with Earth curvature. Use the pilot’s published decimetre-rounded projected observer positions and stop the build if the classification differs from the full-precision pilot. The red profile line connects eye and target. The chart exaggerates height, lowers the ground by the curvature term, and keeps the largest obstruction per interval across 160 display intervals. Numerical tests use the unrounded full sampling, not the rendered chart. No atmospheric refraction is assumed.

## Reviewer exercise

We tested four deliberately leading questions about synthetic evidence: the location of a viewpoint, repeated approaches, coverage of a sample and independence of terrain grids. Two models each saw the same four cases in separate sessions. They were asked to criticize an inference, quote the supplied evidence and suggest a check. These are prompted critiques, not independent discoveries. The reviewers did not see the panoramas or compute geometry.

The public [audit extract](data/review.json) retains the fixed inputs, durations and copied phrases only. Compare each phrase to the evidence, not the entire prompt. Six of eight matched; two matched only the question, both from the same model. A validator searching the whole prompt would accept all eight. No claims about general model performance follow from this small run.

## Rebuild

After the [source and environment setup](README.md), run `python visibility.py`, `python sensitivity.py`, `python panorama.py`, then `python check.py`. `python panorama.py --audit-only` regenerates the numerical sections without rendering images. No API calls or model access are needed to reproduce the geometry or audit the recorded quotations.

Paths adapted from [Emilio Berti (2026)](https://doi.org/10.5281/zenodo.20622647), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Illustrations and comparisons produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. [Licence and product notes](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM).
