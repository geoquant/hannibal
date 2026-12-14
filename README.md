# hannibal

**Where could Hannibal have seen the Po plain in 218 BCE?**

[Polybius, 3.54](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Polybius/3%2A.html#54) puts the view before the day the descent began. In [Livy, 21.35](https://www.gutenberg.org/cache/epub/10907/pg10907-images.html#c35), the column has already set out at daybreak when Hannibal stops on a rise. Neither gives us a coordinate.

That small difference changes the experiment. Testing only the view from the exact summit of each pass could rule out the wrong places. We want to compare what is visible from plausible camp areas **and** from the first stretch of the onward journey.

![The modelled route through Traversette, with two solid red sightlines to the Po plain and one disputed line](preview.jpg)

## Explore the atlas

```sh
python3 serve.py
```

Open [127.0.0.1:8218](http://127.0.0.1:8218). No packages, tokens or source downloads needed to view it. Choose a path, scrub the elevation profile or tilt the relief. **Map the 33 sightlines** compares two modern terrain grids. The **Accounts** tab pairs 14 passages with edition-specific references.

**[Expedition · 24 model viewpoints](EXPEDITION.md)** — choose *Explore at eye level* to pan across the ridges. Move along the path and inspect the terrain between you and any of the 33 lowland locations. The field notes show what happens when the observer shifts just 25 m and where two of eight reviewers quoted a question instead of the evidence.

![Illustrated panorama of the view toward the Po plain](expedition.jpg)

**Pilot result:** from the model high point near Traversette, three lines clear the first grid, all flagged for suspect dips. Two of those same lines clear the Copernicus grid without the flag. None of the other sampled high points or onward locations returned a clear line. This is a small test of specific places, not a route identification. [Methods and limitations](VISIBILITY.md).

The **Agent trial** is a recording, never a launch control. Four separate sessions, two models (A and B) × two excerpts, made one timing claim and one viewpoint claim each. All eight quotations matched the pinned source verbatim. One claim exceeded 220 characters by one. The public extract contains source quotations, line numbers, timings and claim lengths, not session identifiers or generated interpretations. Claims cannot be checked semantically from those metrics; use [the accounts](TEXTS.md) to investigate the episode. The input excerpts were selected in advance. No model picked the viewpoints or calculated the sightlines.

## Two nights in the Alps · WebGL 2

Open [the camp search](http://127.0.0.1:8218/camp.html) after starting the server. Orbit with the mouse or arrow keys, pinch or scroll to change distance, and switch the contours and vertical exaggeration on or off. The small north-up map shows all matches. The orange mask highlights matching ground in a 30.72 km square around the selection. Use **Reveal routes** to compare with existing hypotheses. A flat overview is available when WebGL 2 is missing.

![The interactive camp search at the northernmost of four default patches](camp.jpg)

The [search](CAMP-PROTOCOL.md) scanned 32,640,000 cells without using pass locations. Four patches met the default size and relief assumptions; none had a model sightline to the sampled lowland points. The [texts](CAMP-TEXTS.md) do not require a view from the camp itself. Change one assumption at a time. These are matches to a terrain model, not archaeological discoveries.

## The first six paths

![Elevation profiles of six modelled paths through four different Alpine passes](profiles.svg)

These are six **approach and pass combinations**, not six different passes. The diagram uses the elephant profiles deposited by [Emilio Berti (2026)](https://doi.org/10.5281/zenodo.20622647), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We grouped 95,435 samples by route, normalized each horizontal axis to sample order, and plotted the maximum height in each bin. Neither horizontal position nor chart area measures effort. The paths do not all end at the same point.

The sightline comparison was produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.

The viewer uses a separate calculation: sampling the archived route vectors against the terrain grid, not the publication’s smoothed profiles above. Lengths measure projected path distance, not time. We retain suspect dips rather than silently repair them. The shaded plate and quantized depth illustration derive from Berti’s archive (NASA elevation per the paper); the tilted view exaggerates height, draws tracks over ridges, and is not used for analysis.

[Read the evidence notebook](RESEARCH.md) · [Browse the source library](SOURCES.md) · [Public and private materials](CONTRIBUTING.md)

## Reproduce locally

Python 3.10+ and curl. No accounts or API keys. Check the [source terms](SOURCES.md) before downloading.

```sh
python3 atlas.py fetch             # four English volumes and two original-language editions
python3 atlas.py read              # Polybius 3.47–56, then Livy 21.31–38
python3 atlas.py fetch --terrain --compare  # Zenodo archive + four GLO-30 tiles (~442 MB)
python3 atlas.py fetch --cover     # two WorldCover tiles (~158 MB)
python3 atlas.py verify --terrain --compare --cover # offline SHA-256 checks
python3 atlas.py profiles          # recreate profiles.svg from the verified archive
python3 passages.py                # regenerate the 14 excerpts
# For the terrain build, use a Python 3.12 virtual environment:
python3 -m pip install -r requirements.txt
python3 relief.py                  # shaded plate, depth illustration and tracks
python3 visibility.py              # both sets of line-of-sight calculations
python3 sensitivity.py             # 25 positions around the Traversette observer
python3 panorama.py                # 24 panoramas and 792 terrain sections
python3 camps.py                   # camp search and WebGL textures; use a machine with several GB free RAM
python3 camp_followup.py           # nearby viewpoints around the four default patches
python3 check.py                   # offline checks, including the recorded quotations
```

Downloads stay outside the checkout in `~/.local/share/hannibal/sources/`. No third-party programs from the archive are run. The script stops if a file differs from the pinned version. A changed edition needs review, not an automatic checksum update.
