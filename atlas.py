"""Reproduce the source shelf and six elevation profiles. Python 3.10+, curl."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
CACHE = Path.home() / '.local' / 'share' / 'hannibal' / 'sources'
SOURCES = json.loads((ROOT / 'sources.json').read_text(encoding='utf-8'))


def check_digest(path, expected):
    sha = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            sha.update(block)
    if sha.hexdigest() != expected:
        raise SystemExit(f'Checksum mismatch: {path.name}. Check the edition before updating the manifest.')


def source(entry, fetch=False):
    path = CACHE / entry['file']
    if not path.resolve().is_relative_to(CACHE.resolve()):
        raise SystemExit('Source path outside cache')
    if not path.exists() and fetch:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tempfile.TemporaryDirectory(dir=path.parent) as scratch:
            download = Path(scratch) / 'download'
            subprocess.run(['curl', '-q', '--proto', '=https', '--fail', '--location',
                            '--max-time', '300', '--output', str(download), '--', entry['url']], check=True)
            check_digest(download, entry['sha256'])
            download.rename(path)
    if not path.is_file():
        raise SystemExit(f'Missing {path.name}. Run the fetch command first.')
    check_digest(path, entry['sha256'])
    return path


def read_accounts():
    for name, edition, start, finish in [
        ('Polybius 3.47–56', 'pg44125.txt', '+47.+ The elephants', '+57.+'),
        ('Livy 21.31–38', 'pg10907.txt', '31. He orders them, roused', '39. Very opportunely'),
    ]:
        text = source(next(s for s in SOURCES if s['file'] == edition)).read_text(encoding='utf-8-sig')
        begin = text.index(start)
        print(name, text[begin:text.index(finish, begin)].strip(), sep='\n\n', end='\n\n')


def elevation_profiles():
    archive = source(next(s for s in SOURCES if s['file'].endswith('data.zip')))
    routes = {}
    with ZipFile(archive) as z, z.open('data/elephant/profile.csv') as raw:
        for row in csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8')):
            profile = routes.setdefault(row['route'], [])
            if int(row['step']) != len(profile) + 1:
                raise ValueError('Unexpected step sequence')
            profile.append(float(row['elevation']))
    names = {'ColClapier': 'Clapier', 'ColMontgenevre': 'Montgenèvre',
             'ColMontCenis': 'Mont Cenis', 'ColTraversette': 'Traversette'}
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 760" width="1000" height="760">',
           '<title>Six modelled paths from the Rhône to the Po valley</title>',
           '<rect width="1000" height="760" fill="#f7f2e7"/>',
           '<g font-family="Georgia,serif" fill="#1b3537">',
           '<text x="36" y="53" font-size="34">Six paths, four Alpine passes</text>',
           '<text x="36" y="83" font-family="sans-serif" font-size="16">Elevation in metres · each path runs left to right by sample order, not distance or time</text>']
    for i, (key, heights) in enumerate(routes.items()):
        parts = key.split(' -> ')
        label = names[next(p for p in parts if p in names)]
        via = 'Grimone &amp; Gap' if parts[1] == 'ColGrimone' else 'Grenoble &amp; ' + parts[2]
        y = 183 + 96*i
        # Preserve each bin's highest point so a narrow pass does not disappear.
        width = 620
        bins = [max(heights[j*len(heights)//width:(j+1)*len(heights)//width]) for j in range(width)]
        points = ' '.join(f'{255+j},{y-h/40:.1f}' for j,h in enumerate(bins))
        svg.extend([f'<text x="36" y="{y-33}" font-size="23">{label}</text>',
                    f'<text x="36" y="{y-10}" font-family="sans-serif" font-size="14">via {via}</text>',
                    f'<polygon points="255,{y} {points} 874,{y}" fill="#a4bcac"/>',
                    f'<polyline points="{points}" fill="none" stroke="#1b5755" stroke-width="1.5"/>',
                    f'<circle cx="{255+bins.index(max(bins))}" cy="{y-max(bins)/40:.1f}" r="4" fill="#b9471b"/>',
                    f'<text x="968" y="{y-30}" text-anchor="end" font-size="17">{max(bins):,.0f} m</text>'])
    svg.extend(['<text x="36" y="706" font-family="sans-serif" font-size="15">Dots mark the highest sampled cell, not surveyed pass heights. Paths are hypotheses, not GPS tracks.</text>',
                '<text x="36" y="733" font-family="sans-serif" font-size="14">Adapted from E. Berti (2026), elephant profiles · doi:10.5281/zenodo.20622647 · CC BY 4.0</text>',
                '</g></svg>'])
    (ROOT / 'profiles.svg').write_text('\n'.join(svg)+'\n', encoding='utf-8')
    print(f'{len(routes)} paths, {sum(map(len,routes.values())):,} elevation samples')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('command', choices=['fetch','verify','read','profiles'])
    cli.add_argument('--terrain', action='store_true', help='include the 272 MB archive when fetching or verifying')
    cli.add_argument('--compare', action='store_true', help='include four Copernicus tiles (~170 MB)')
    cli.add_argument('--cover', action='store_true', help='include ESA WorldCover 2021 land cover tiles (~158 MB)')
    args = cli.parse_args()
    if args.command == 'profiles':
        elevation_profiles()
    elif args.command == 'read':
        read_accounts()
    else:
        tiles = json.loads((ROOT/'copernicus.json').read_text()) if args.compare else []
        cover = json.loads((ROOT/'worldcover.json').read_text()) if args.cover else []
        for entry in SOURCES + tiles + cover:
            if args.terrain or not entry['file'].endswith('.zip'):
                print('Verified:', source(entry, args.command == 'fetch').name)
