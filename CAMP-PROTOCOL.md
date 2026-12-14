# Camp search · first screen

Written before viewing the candidate counts. This is an exploratory screen, not a preregistered study. We already know the proposed routes and the terrain pilot. No route or pass coordinates go into the search. Modern geography can generate false positives and erase ancient possibilities.

1. Scan a rectangle inside the four available Copernicus GLO-30 tiles. EPSG:3064 bounds 270000–414000 E, 4884000–5088000 N. Sample every 30 m. This is one western Alps study window, not the entire mountain chain.
2. Consider 1,600–3,200 m, slope ≤10° by centred differences, excluding cell centres mapped as permanent water, permanent snow/ice, built-up or herbaceous wetland in ESA WorldCover 2021. This is a modern surface scenario, not ancient land use. Forest remains eligible. Find edge-connected patches ≥3 ha, skipping patches touching the boundary. Use the member cell closest to the patch centroid as its representative (row-major tie break). Count all patches, not just a shortlist.
3. Saddle proxy: at a radius of 2 km, test eight axes 22.5° apart. Look for opposing directions at least 100 m lower and a perpendicular pair at least 100 m higher. This measures relief, not traversability. Compare nearby thresholds, and leave this assumption switchable.
4. Compare gross patch area against hypothetical footprints, starting at 20 ha (20,000 people × 10 m², excluding animals, provisions and circulation). Allow smaller or larger footprints. This arithmetic is a scale reference, not a claim about numbers present, density or whether a camp was split across the landscape. Also flag proximity to modern mapped permanent water; never infer the presence or absence of drinkable water.
5. From each representative test the same 33 Po lowland targets, spacing ≤10 m, curvature and eye height as in VISIBILITY.md. Contrast patches that meet the saddle condition with other gentle patches, including the same footprint cutoff. This comparison is descriptive, not randomized or matched. The view could instead have been on a nearby rise. A zero result does not rule out a camp.
6. Freeze the output before overlaying previously proposed routes. Never select a historical winner. Report results even if the combined screen admits no patches.

## Observations after the screen

The first run of `data/camps.json` had SHA-256 `12b0013da0c5a349d225eb4d9c52596a40a15b01ebf706fb6683e7c44aab314e`. Adding the WebGL display texture and rerunning the search gave the same digest. This is a local reproducibility note, not proof of independent blinding. `camps.py` uses only the fixed `locations` array from the pilot. Neither that script nor `camp_followup.py` reads the candidate routes. `camp.js` loads them separately for optional comparison.

| Minimum gross area | Patches | With view | Also saddle-shaped (100 m) | Saddle-shaped with view |
|---:|---:|---:|---:|---:|
| 3 ha | 4,286 | 47 | 168 | 0 |
| 10 ha | 916 | 7 | 25 | 0 |
| 20 ha | 299 | 1 | 4 | 0 |
| 40 ha | 78 | 0 | 2 | 0 |

At 20 ha, relaxing the saddle contrast to 50 m admits 15 patches; tightening it to 150 m admits none. Three of the four default representatives are within 1 km of a sampled water cell. **No view is common even among the controls**: only one of 295 non-saddles of 20 ha or more has a clear line. Do not read the zero among four as evidence against any pass. The four centres are roughly 3–15 km from the closest displayed path. The route comparison uses Euclidean point-to-segment distance on the simplified model paths, not a walkability test.

### What was measured

- [The ancient accounts](CAMP-TEXTS.md) do not set the numerical cutoffs. The elevation filter retains 16,120,457 cells. Of those, 927,867 meet the slope rule and 812,533 also pass the land-cover screen. Those cells form 112,521 components before the area and boundary exclusions. Each retained square contributes 900 m². A chain of narrow connections may join separate benches, and local roughness can disappear at this resolution. The centre is a proxy, not necessarily a place to pitch a tent.
- The saddle score is the largest, over the eight axes, of the smallest signed contrast among the four directions. It is rounded down to integral metres. Terrain outside the screen may enter a ring where source coverage permits. A ridge shoulder can pass this test. A real crossing could fail. Distance to water is from the representative cell to the closest 30 m sampled water cell in the window, rounded to metres. It is not distance to a spring, a guarantee of drinkability or reconstructed ancient hydrology.
- The [sightline calculation](VISIBILITY.md) uses the native GLO-30 surface and the same projected lowland points for every patch, irrespective of route. Two early rejection stages sample a subset of the full line indices. Any surviving line is checked at ≤10 m intervals, with 1.7 m observer height and curvature, but no refraction. We checked the optimized implementation against the unshortened pilot code for all 299 large patches and all other positive centres (11,385 lines). A single location with several clear targets is counted once.
- **Follow-up, chosen after seeing the zero:** test a 90 m lattice in a 1 km radius around each default centre. The 385 locations per patch include the original centre, with no slope, land-use or accessibility filter. None of the 1,540 positions cleared a line to any of the 33 targets. This does not test all ground, every direction or a longer walk. There are many reasons an army might be able to see a region without seeing our chosen ground points.
- The WebGL plate uses 60 m block means, rounded to metres, draped with the 30 m patch mask. Lighting, shadows, colours, atmospheric haze and an optional ×1.35 height scale are illustrative. Contours are spaced 100 m vertically. Patch numbers are the row-major component order after the first screen, **not rankings**. The follow-up file indexes the same order from zero, the viewer from one.

### Reading check

Two models in six separate sessions saw both short excerpts (Polybius lines 9922–9927, Livy 6386–6394) without route names or coordinates. Each answered one question about explicit duration, campsite size or water, or exact elevation. Both returned yes for duration and unstated for the others. Four quotations were exact. Two flattened a wrapped line: the original strict check rejected them, but a separate whitespace-normalized comparison matched all six. This is a test of quotation fidelity, not independent historical testimony. `data/camp-readings.json` contains only the question category, anonymous reader letter, answer, cited public-domain words, exact-match flag and duration.

### Reproduction and rights

See the [build instructions](README.md). The calculations and displayed records require no hosted inference. `data/camps.json` stores horizontal spans `[column, row, length]` at 30 m and representative indices `x, y`. The north-west outer corner is `(270000, 5088000)`; centres are half a cell inward. A 30 m screen is not suitable for navigation or identifying archaeological remains.

Relief and analysis produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. [Product terms](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM).

© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. [Zanaga et al., ESA WorldCover 10 m 2021 v200](https://doi.org/10.5281/zenodo.7254221), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [official documentation](https://esa-worldcover.org/en/data-access). We sampled the class at each centre, excluded classes 50, 70, 80 and 90, and derived a distance layer and water tint. Current reservoirs, forests and ice are not evidence for those conditions in 218 BCE. Optional path overlay adapted from [Emilio Berti, 2026](https://doi.org/10.5281/zenodo.20622647), CC BY 4.0.
