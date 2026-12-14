"""Post-screen check. Read but never re-rank or change the original camp search."""
import json
from hashlib import sha256
import numpy as np
from camps import OUT, GEO, CELL, views, xy
from visibility import copernicus


def main():
    raw=(OUT/'camps.json').read_bytes()
    sites=json.loads(raw)['sites']
    targets=json.loads((OUT/'visibility.json').read_text())['locations']
    terrain=copernicus()
    results={}
    for index,s in enumerate(sites):
        if s['cells']*CELL**2<200000 or s['saddle']<100:
            continue
        # 90 m grid within 1 km, no requirement that the observer stand on the patch.
        search=[dict(x=s['x']+a*3,y=s['y']+b*3) for a in range(-11,12) for b in range(-11,12)
                if (a*a+b*b)*90**2<=1000**2]
        views(search,terrain,targets)
        clear=[p for p in search if p['clear']]
        lon,lat=GEO.transform(*xy([s]))
        results[index]=dict(lon=round(float(lon[0]),5),lat=round(float(lat[0]),5),tested=len(search),clear=clear)
        print(index,len(search),len(clear),'positions with a clear line')
    data=dict(sha256=sha256(raw).hexdigest(),sites=results)
    (OUT/'vicinity.json').write_text(json.dumps(data,indent=2)+'\n')


if __name__=='__main__':main()
