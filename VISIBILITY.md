# Terrain pilot · a sample of the Po plain

**Fixed before computing sightlines:** use the same 7 × 7 grid for all six paths. In EPSG:3064 metres, centre it at (396000, 4992000), approximately Turin; offset each axis by −15 to +15 km in 5 km steps. Keep only points with interpolated DEM elevation 150–300 m as a simple lowland proxy. The upper limit was fixed first; a DEM quality check before computing any sightlines revealed implausible depressions (including a grid vicinity around 16 m among neighbours above 200 m), so a lower guard was added. No hand-picked gaps or route-specific changes. Compare the pass-area high point with 1, 2, 3, 4 and 5 km onward along the model path. Use 1.7 m eye height, ground endpoints, Earth curvature and no atmospheric refraction.

## Result

Of 33 retained lowland points, **three have a geometrically clear profile from the Traversette high-point proxy; all three are flagged**. No sampled onward point has a clear profile. The two approaches to each of Montgenèvre and Traversette share their respective pass geometry; these are four distinct local tests, not six independent observations.

| Shapefile IDs | Model pass | High point (approx. m) | Along-path offset from model node (km) | Clear at 0 km | Clear at each of 1–5 km |
|---|---|---:|---:|---:|---:|
| 0, 4 | Montgenèvre | 1,886 | +5.04 | 0 | 0 |
| 1, 5 | Traversette | 2,944 | +0.001 | 3 flagged | 0 |
| 2 | Clapier | 2,480 | −6.62 | 0 | 0 |
| 3 | Mont Cenis | 2,097 | +4.71 | 0 | 0 |

Every clear profile crosses interpolated terrain below 150 m, suspiciously low for this area. This flag does not establish that the dips caused the result. Excluding flagged profiles conservatively leaves **no unflagged positives**. Neither count establishes what a person could see in antiquity. This tiny grid is not the whole plain or an area estimate. A negative result does not exclude nearby viewpoints, other lowlands or a nonliteral reading of the accounts. No camp, city recognition or route identification is inferred.

## Cross-check on a second grid

After seeing the suspect dips, we repeated the test on [Copernicus GLO-30](https://registry.opendata.aws/copernicus-dem/). This is a sensitivity check, not an independent historical observation. Freeze the first run’s projected coordinates, including all 33 targets, without selecting new maxima or refiltering targets. Recompute observer, endpoint and intermediate heights on a mosaic of four one-arcsecond tiles. Convert EPSG:3064 to longitude/latitude, then interpolate between grid posts. Keep the same curvature, spacing, eye height and ground endpoints.

**Two of the three lines also clear this grid**, to (406000, 4977000) and (411000, 4977000); neither crosses a flagged depression there. The line to (411000, 4982000) does not clear. The other sampled locations all return zero. This does not explain *why* one line changed, or validate the suspect heights in the first grid. The two surfaces can share input data and systematic errors. A small shift in observer, target height or atmospheric assumptions could change the result.

In the JSON, `locations` holds projected metre pairs. `clear` and `comparison` index these pairs, starting at zero, for the archive and GLO-30 respectively. `suspect` and `comparisonSuspect` flag subsets. The viewer counts the intersection of clear lines **before** any exclusion, not the number of unflagged lines in the first grid.

Comparison produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. [Product and licence](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM). The source tiles are not distributed.

## Reproduce and audit

Run `python -B visibility.py` beside `atlas.py` with Python 3.10+, NumPy, rasterio, pyproj and pyshp, with `data.zip` and the [comparison tiles](copernicus.json) already cached via `python atlas.py fetch --terrain --compare`. No download. Adapted from Emilio Berti, *Energy costs of Hannibal’s alpine crossing*, [Zenodo 20622647](https://doi.org/10.5281/zenodo.20622647), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). `atlas.source()` verifies the archive against `sources.json`. The output is a new calculation, not a result reported by the source author.

- **Elevation.** `data/dem.tif` is a modern ~26.28 m grid with nominal scale 1 and no explicit vertical unit. Use **raw / 10 − 22** as an empirical metre approximation, not a documented datum. The offset approximates the median mismatch with `data/elephant/profile.csv` and cancels from relative clearances, but affects the lowland filter and reported heights. Against all 95,435 profile rows (one-based cell IDs), median absolute difference is 1.17 m, 95th percentile 9.87 m; individual discrepancies exceed 1 km. The profiles are smoothed, not independent ground truth or error bounds. Bounds violations and tagged nodata (65535) in any interpolation neighbourhood stop the run; untagged artefacts may remain.
- **High point.** Follow `data/elephant/routes.shp` in stored order toward the Po, retaining loops and bridging small part gaps by straight lines (largest ~117 m; Traversette has gaps up to ~58 m on the descent). Use horizontal polyline distance, not walking distance. Sample every edge at ≤10 m including vertices; take the first highest bilinear sample on the entire path. Verify it lies within 10 km along the path of the nearest vertex to the corresponding `data/nodes.shp` pass node (vertex within 5 m). Thus it also maximizes the sampled pass segment. An initial 6 km proximity check failed at Clapier; the wider check does not move the maximum. Offsets are positive onward. These nodes and maxima are **not** surveyed summits; at Clapier even +5 km precedes the model node. The highest sample can differ from the smoothed profile peak.
- **Geometry.** For projected separation `D` metres and interior fraction `t`, interpolate linearly between eye and lowland ground elevations and subtract `t(1−t)D²/(2R)` with `R = 6,371,000 m`. Count only strictly positive clearance over bilinear terrain at every interior step (≤10 m). Heights and coordinates are rounded only for output. This spherical approximation ignores map distortion, subpixel ridges, vegetation change, snow, atmospheric effects and human perception. The script checks short flat, raised and long curved synthetic cases and matching samples on shared legs.

`data/visibility.json`: `method` and `crs` are strings; `targets` is the common integer denominator. `routes[]` has zero-based integer `id`, string `passName`, signed integer `offsetM`, and `samples[]` with integer `km` (0–5), numeric `easting`, `northing`, `height` (ground, metres), integer `visible` (geometric count) and integer `uncertain` (subset of `visible` crossing suspect lows). The flag is a quality screen, not a confidence interval.
