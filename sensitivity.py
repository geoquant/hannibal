"""Offline Traversette GLO-30 observer sensitivity, EPSG:3064 metres.

Run python -B sensitivity.py with the project on PYTHONPATH and the inputs
cached as in VISIBILITY.md. Uses data/visibility.json for fixed target XY.
See VISIBILITY.md for Berti and Copernicus attribution and model limits.
"""
from collections import Counter
import json
from zipfile import ZipFile

import numpy as np

from atlas import ROOT, SOURCES, source
from visibility import PASSES, copernicus, counts, layer, terrain, viewpoints


def model_high():
    # Recover full precision rather than using rounded JSON observer coordinates.
    archive = next(s for s in SOURCES if s['file'].endswith('data.zip'))
    with ZipFile(source(archive)) as z:
        route = layer(z, 'elephant/routes')[1]
        assert 'ColTraversette' in route.record[0]
        nodes = {r.record[0]: r.shape.points[0] for r in layer(z, 'nodes')}
        _, points = viewpoints(route.shape, nodes[PASSES['ColTraversette']], terrain(z))
    return points[0, :2]


def main():
    pilot = json.loads((ROOT / 'data' / 'visibility.json').read_text(encoding='utf-8'))
    xy = np.asarray(pilot['locations'])
    assert pilot['crs'] == 'EPSG:3064' and pilot['targets'] == len(xy) == 33
    centre = model_high()
    height = copernicus()
    targets = np.column_stack((xy, height(*xy.T)))
    offsets = range(-50, 51, 25)
    hits = Counter()
    flagged = Counter()
    results = {}
    print('North offset (m) | clear counts for east offsets (m):', *offsets)
    for north in reversed(offsets):
        row = []
        for east in offsets:
            x, y = centre + (east, north)
            clear, suspect = counts((x, y, height(x, y)), targets, height)
            results[east, north] = clear, suspect
            hits.update(clear)
            flagged.update(suspect)
            row.append(len(clear))
        print(f'{north:>16} |', *row)
    cells = [dict(east=east, north=north, clear=clear) for (east, north), (clear, _) in results.items()]
    (ROOT/'data'/'offsets.json').write_text(json.dumps(cells,indent=2)+'\n',encoding='utf-8')
    print('Centre (zero-based clear, flagged):', results[0, 0])
    print('Count -> positions:', dict(sorted(Counter(len(c) for c, _ in results.values()).items())))
    for i in sorted(hits):
        print(f'Target {i} {xy[i].tolist()}: {hits[i]} clear, {flagged[i]} flagged')
    for route_id in (1, 5):
        sample = pilot['routes'][route_id]['samples'][0]
        assert np.array_equal(centre.round(1), [sample['easting'], sample['northing']])
        assert results[0, 0] == (sample['comparison'], sample['comparisonSuspect'])


if __name__ == '__main__':
    main()
