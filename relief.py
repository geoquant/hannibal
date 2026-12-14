"""Build a shaded atlas plate and synchronized route traces from the Zenodo archive."""
import json
from zipfile import ZipFile

import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.windows import from_bounds

from atlas import ROOT, SOURCES, source
from visibility import layer, terrain

# EPSG:3064, north up. One map unit is 100 metres.
LEFT, TOP, WIDTH, HEIGHT = 148000, 5080000, 2700, 1900


def point(x, y):
    return [round((x - LEFT) / 100, 2), round((TOP - y) / 100, 2)]


def plate(dem, out):
    window = from_bounds(LEFT, TOP - HEIGHT*100, LEFT + WIDTH*100, TOP, dem.transform)
    grid = dem.read(1, window=window, out_shape=(HEIGHT*2, WIDTH*2),
                    resampling=Resampling.average, masked=True)
    if grid.mask.any():
        raise ValueError('Map contains nodata')
    h = grid.data.astype('float32') / 10 - 22
    # Quantized only for the tilted illustration; never used for analysis.
    preview = Image.fromarray(h).resize((WIDTH, HEIGHT), Image.Resampling.BOX)
    Image.fromarray(np.clip(np.rint(np.array(preview)/20), 0, 255).astype('uint8')).save(out/'depth.png')
    # Oblique light from upper left with a broad ambient component.
    dy, dx = np.gradient(h, 50)
    light = (0.72 + 1.55 * dx + 1.12 * dy) / np.sqrt(1 + 4.5*(dx*dx+dy*dy))
    # Exact palette and deterministic paper grain. No satellite imagery.
    stops = [0, 300, 750, 1400, 1950, 2500, 3000, 4000]
    colors = [(236,225,195), (226,221,187), (174,191,158), (144,165,148),
              (175,179,161), (209,205,185), (245,242,225), (255,255,251)]
    grain = np.random.default_rng(218).normal(0, 3, h.shape).astype('float32')
    rgb = np.empty((*h.shape, 3), dtype='uint8')
    for channel, shades in enumerate(zip(*colors)):
        base = np.interp(h, stops, shades).astype('float32')
        shade = base + grain + (light-.7) * [91, 82, 67][channel]
        rgb[..., channel] = np.clip(shade, 0, 255)
    Image.fromarray(rgb).save(out/'relief.webp', quality=86, method=5)


def traces(z):
    routes = layer(z, 'elephant/routes')
    nodes = {r.record[0]: point(*r.shape.points[0]) for r in layer(z, 'nodes') if r.record[0] != 'Po Valley'}
    height = terrain(z)
    result = []
    for route in routes:
        key = route.record[0]
        # Use vector lengths, not the longer raster staircase of profile cells.
        coords = np.array(route.shape.points)
        lengths = np.hypot(*np.diff(coords, axis=0).T)
        if max(lengths[np.array(route.shape.parts[1:])-1], default=0) > 120:
            raise ValueError('Large gap between route parts')
        s = np.r_[0, lengths.cumsum()]
        m = np.unique(np.concatenate([np.linspace(a, b, int(np.ceil((b-a)/10))+1)
                                      for a, b in zip(s, s[1:])]))
        east, north = (np.interp(m, s, axis) for axis in coords.T)
        elevation = height(east, north)
        km = m / 1000
        indices = np.unique(np.r_[0:len(km):25, elevation.argmax(), len(km)-1])
        path = [[*point(east[i], north[i]), round(km[i], 2), round(elevation[i])] for i in indices]
        assert all(0 < x < WIDTH and 0 < y < HEIGHT for x, y, _, _ in path)
        result.append(dict(key=key, path=path))
    return dict(left=LEFT, top=TOP, width=WIDTH, height=HEIGHT, nodes=nodes, routes=result)


if __name__ == '__main__':
    out = ROOT / 'data'
    out.mkdir(exist_ok=True)
    archive = source(next(s for s in SOURCES if s['file'].endswith('data.zip')))
    with ZipFile(archive) as z, rasterio.open(f'zip://{archive}!data/dem.tif') as dem:
        assert dem.crs.to_epsg() == 3064
        data = traces(z)
        plate(dem, out)
        (out/'routes.json').write_text(json.dumps(data, separators=(',', ':'), ensure_ascii=False)+'\n', encoding='utf-8')
