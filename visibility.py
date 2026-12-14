"""Offline Po plain terrain pilot. See VISIBILITY.md for assumptions and limits."""
import csv
import io
import json
from zipfile import ZipFile

import numpy as np
import rasterio
import shapefile
from pyproj import CRS, Transformer

from atlas import ROOT, SOURCES, source

PASSES = {'ColMontgenevre': 'Col de Montgenèvre', 'ColTraversette': 'Col de la Traversette',
          'ColClapier': 'Col de Clapier', 'ColMontCenis': 'Col du Mont-Cenis'}
RADIUS = 6_371_000
STEP = 10  # metres, less than half a pixel


def layer(z, name):
    files = {ext: io.BytesIO(z.read(f'data/{name}.{ext}')) for ext in ('shp', 'shx', 'dbf')}
    if CRS.from_wkt(z.read(f'data/{name}.prj').decode()).to_epsg() != 3064:
        raise ValueError('Unexpected vector CRS')
    with shapefile.Reader(**files) as reader:
        return reader.shapeRecords()


def copernicus():
    tiles = json.loads((ROOT/'copernicus.json').read_text())
    grid = np.empty((7200, 7200), dtype='float32')
    for tile in tiles:
        north, east = tile['north'], tile['east']
        with rasterio.open(source(tile)) as dem:
            assert dem.crs.to_epsg() == 4326 and dem.shape == (3600, 3600)
            assert np.allclose(dem.xy(0, 0), [east, north+1], rtol=0, atol=1e-8)
            i, j = (45-north)*3600, (east-6)*3600
            grid[i:i+3600, j:j+3600] = dem.read(1, masked=True).filled(np.nan)
    assert len({(t['north'], t['east']) for t in tiles}) == 4
    to_geo = Transformer.from_crs(3064, 4326, always_xy=True)

    def height(x, y):
        lon, lat = to_geo.transform(x, y)
        r, c = (46-lat)*3600, (lon-6)*3600
        i, j = np.floor(r).astype(int), np.floor(c).astype(int)
        if i.min()<0 or j.min()<0 or i.max()>=7199 or j.max()>=7199:
            raise ValueError('Outside comparison tiles')
        u, v = c-j, r-i
        h = (1-v)*((1-u)*grid[i,j]+u*grid[i,j+1])+v*((1-u)*grid[i+1,j]+u*grid[i+1,j+1])
        if not np.isfinite(h).all():
            raise ValueError('Missing Copernicus data')
        return h
    return height


def terrain(z):
    with rasterio.MemoryFile(z.read('data/dem.tif')) as mem, mem.open() as dem:
        if dem.crs.to_epsg() != 3064 or min(dem.res) < 2 * STEP:
            raise ValueError('Unexpected DEM grid')
        raw, inverse, nodata = dem.read(1), ~dem.transform, dem.nodata

    # TIFF values are not metres. Check the approximate conversion against
    # the archive's profile table (one-based row-major cell numbers).
    with z.open('data/elephant/profile.csv') as data:
        rows = csv.DictReader(io.TextIOWrapper(data, encoding='utf-8'))
        pairs = [(raw.flat[int(r['cell']) - 1], float(r['elevation'])) for r in rows]
    values, metres = np.array(pairs).T
    errors = np.abs(values / 10 - 22 - metres)
    print(f'Profile rows {len(errors)}, absolute error median/p95: {np.quantile(errors, [.5, .95])} m')
    if np.quantile(errors, .95) > 15:
        raise ValueError('Elevation conversion inconsistent with profiles')

    def height(x, y):
        c, r = inverse * (x, y)
        c, r = c - .5, r - .5  # interpolate between pixel centres
        i, j = np.floor(r).astype(int), np.floor(c).astype(int)
        if i.min() < 0 or j.min() < 0 or i.max()+1 >= raw.shape[0] or j.max()+1 >= raw.shape[1]:
            raise ValueError('Outside DEM')
        a, b, d, e = raw[i, j], raw[i, j+1], raw[i+1, j], raw[i+1, j+1]
        if any(np.any(v == nodata) for v in (a, b, d, e)):
            raise ValueError('Missing DEM data')
        u, v = c - j, r - i
        return ((1-v)*((1-u)*a + u*b) + v*((1-u)*d + u*e)) / 10 - 22

    return height


def viewpoints(shape, node, height):
    p = np.array(shape.points)
    lengths = np.hypot(*np.diff(p, axis=0).T)
    if lengths[np.array(shape.parts[1:])-1].max() > 120:
        raise ValueError('Large gap in multipart path')
    s = np.r_[0, lengths.cumsum()]
    anchor = np.hypot(*(p - node).T).argmin()
    if np.linalg.norm(p[anchor] - node) > 5:
        raise ValueError('Pass node not matched')

    def at(distances):
        x, y = (np.interp(distances, s, axis) for axis in p.T)
        return x, y, height(x, y)

    # Subdivide each edge, retaining vertices. Repeated pass legs use the
    # same spacing regardless of the length of the approach from the Rhône.
    grid = np.unique(np.concatenate([np.linspace(a, b, int(np.ceil((b-a)/STEP))+1)
                                     for a, b in zip(s, s[1:])]))
    _, _, h = at(grid)
    crest = grid[h.argmax()]
    offset = crest - s[anchor]
    if abs(offset) >= 10000 or crest + 5000 > s[-1]:
        raise ValueError('Whole-path maximum outside pass segment or too little onward path')
    return round(float(offset)), np.array(at(crest + 1000*np.arange(6))).T


def clearance(ground, t, distance, start, end):
    bulge = t*(1-t)*distance**2 / (2*RADIUS)
    return (1-t)*(start + 1.7) + t*end - bulge - ground


def counts(point, targets, height):
    x, y, h = point
    clear, suspect = [], []
    for n, (tx, ty, th) in enumerate(targets):
        distance = np.hypot(tx-x, ty-y)
        t = np.linspace(0, 1, int(np.ceil(distance/STEP))+1)[1:-1]
        ground = height(x + t*(tx-x), y + t*(ty-y))
        if np.all(clearance(ground, t, distance, h, th) > 0):
            clear.append(n)
            if ground.min() < 150:
                suspect.append(n)
    return clear, suspect


def main():
    # A short flat profile clears at midpoint; a ridge or long chord does not.
    assert 0.82 < clearance(200, .5, 1000, 200, 200) < 0.84
    assert clearance(201, .5, 1000, 200, 200) < 0
    assert clearance(200, .5, 80000, 200, 200) < -120
    with ZipFile(source(next(s for s in SOURCES if s['file'].endswith('data.zip')))) as z:
        paths = layer(z, 'elephant/routes')
        nodes = {r.record[0]: r.shape.points[0] for r in layer(z, 'nodes')}
        height = terrain(z)
    offsets = np.arange(-15000, 15001, 5000)
    x, y = np.meshgrid(396000 + offsets, 4992000 + offsets)
    h = height(x, y)
    targets = np.stack([x, y, h], axis=-1)[(h >= 150) & (h <= 300)]
    assert len(paths) == 6 and 0 < len(targets) <= 49
    alternate = copernicus()
    comparison_targets = targets.copy()
    comparison_targets[:, 2] = alternate(*targets[:, :2].T)
    routes = []
    for i, path in enumerate(paths):
        name, = [v for k, v in PASSES.items() if k in path.record[0]]
        offset, points = viewpoints(path.shape, nodes[name], height)
        assert 1700 < points[0, 2] < 3100 and points[:, 2].min() > 150
        samples = []
        for km, point in enumerate(points):
            clear, suspect = counts(point, targets, height)
            east, north, elevation = map(float, point)
            other_height = float(alternate(np.array([east]), np.array([north]))[0])
            other, other_suspect = counts((east, north, other_height), comparison_targets, alternate)
            samples.append(dict(km=km, easting=round(east, 1), northing=round(north, 1),
                                height=round(elevation, 1), visible=len(clear), uncertain=len(suspect),
                                clear=clear, suspect=suspect, comparison=other, comparisonSuspect=other_suspect,
                                comparisonHeight=round(other_height, 1)))
        routes.append(dict(id=i, passName=name, offsetM=offset, samples=samples))
        print(i, name, offset, [s['visible'] for s in samples], '/', len(targets))
    for a, b in [(0, 4), (1, 5)]:
        assert routes[a]['samples'] == routes[b]['samples']
    result = dict(method='Pilot: modern DEM, approximate heights, 1.7 m eye, ground endpoints, '
                         '≤10 m bilinear steps, spherical curvature, no refraction. Visible includes '
                         'uncertain profiles crossing suspect lows. See VISIBILITY.md.',
                  crs='EPSG:3064', targets=len(targets), locations=targets[:, :2].astype(int).tolist(), routes=routes)
    out = ROOT / 'data' / 'visibility.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
