"""Render cylindrical terrain illustrations. The visibility audit uses the native grid separately."""
import argparse
import json
from math import atan2, degrees, hypot
import numpy as np
from PIL import Image
from pyproj import Transformer
from atlas import ROOT
from visibility import RADIUS, STEP, clearance, copernicus

OUT = ROOT/'data'/'views'
DENSITY = 18  # pixels per degree
WIDTH, HEIGHT = 180*DENSITY, 90*DENSITY
UP = 40
CELL = 25
WEST, NORTH = 270000, 5090000


def grid(height):
    # Secondary uniform UTM grid for drawing only. Keep a mask at mosaic edges.
    x = np.arange(WEST, 430000, CELL)
    y = np.arange(NORTH, 4860000,-CELL)
    g = np.full((len(y),len(x)), np.nan, dtype='float32')
    to_geo = Transformer.from_crs(3064,4326,always_xy=True)
    for start in range(0,len(y),128):
        u,v = np.meshgrid(x,y[start:start+128])
        lon,lat = to_geo.transform(u,v)
        good = (lon>6.001)&(lon<7.999)&(lat>44.001)&(lat<45.999)
        if good.any():
            g[start:start+128][good] = height(u[good],v[good])
    return g


def frame(g, x, y, eye, centre):
    # Sample an outward ray at each azimuth, with more detail near the observer.
    distances = np.r_[.5:60:.5,60:500:2,500:3000:6,3000:16000:25,16000:105000:65].astype('float32')
    ux,vy = (x-WEST)/CELL, (NORTH-y)/CELL
    ix,iy = int(ux),int(vy)
    local = np.array([1-vy+iy,vy-iy]) @ g[iy:iy+2,ix:ix+2] @ np.array([1-ux+ix,ux-ix])
    correction = (eye-1.7-local)*np.maximum(0,1-distances/150)**2
    rays = np.deg2rad(centre - 90 + np.arange(WIDTH)/DENSITY)
    angles = (UP-np.arange(HEIGHT)/DENSITY).astype('float32')
    result = np.empty((HEIGHT,WIDTH,3),dtype='uint8')
    sky = np.array([254,233,193]) + np.clip(angles[:,None]/33,0,1)**.55 * np.array([-143,-71,-3])
    result[:] = sky[:,None,:]
    rng = np.random.default_rng(218)
    for left in range(0,WIDTH,180):
        bearings = rays[left:left+180,None]
        d = distances[None,:]
        u = ((x-WEST)+np.sin(bearings)*d)/CELL
        v = ((NORTH-y)-np.cos(bearings)*d)/CELL
        i,j = np.floor(u).astype('int32'),np.floor(v).astype('int32')
        a,b = u-i,v-j
        inside = (i>=1)&(j>=1)&(i<g.shape[1]-2)&(j<g.shape[0]-2)
        i,j = i.clip(0,g.shape[1]-2),j.clip(0,g.shape[0]-2)
        h00,h01,h10,h11 = g[j,i],g[j,i+1],g[j+1,i],g[j+1,i+1]
        h = (1-b)*((1-a)*h00+a*h01)+b*((1-a)*h10+a*h11)
        h += correction
        alt = np.rad2deg(np.arctan2(h-eye-d*d/(2*RADIUS),d))
        alt[~inside|~np.isfinite(h)] = -91
        skyline = np.maximum.accumulate(alt,axis=1)
        # The first intersection with a rising skyline owns the pixel.
        hit = np.array([np.searchsorted(row,angles) for row in skyline])
        valid = hit<len(distances)
        r,c = np.where(valid)
        index = hit[r,c]
        def take(field):
            return field[r,index]
        z,depth = take(h),distances[index]
        # Blend central-difference normals across coarse cells to avoid a faceted foreground.
        ui,vi,ua,vb=take(i),take(j),take(a),take(b)
        def value(du,dv):
            return np.nan_to_num(g[vi+dv,ui+du],nan=0.)
        dx = ((1-vb)*((1-ua)*(value(1,0)-value(-1,0))+ua*(value(2,0)-value(0,0)))+
              vb*((1-ua)*(value(1,1)-value(-1,1))+ua*(value(2,1)-value(0,1))))/(2*CELL)
        dy = ((1-ua)*((1-vb)*(value(0,1)-value(0,-1))+vb*(value(0,2)-value(0,0)))+
              ua*((1-vb)*(value(1,1)-value(1,-1))+vb*(value(1,2)-value(1,0))))/(2*CELL)
        sun = (.5+.78*dx+.38*dy)/np.sqrt(1+dx*dx+dy*dy)
        tone = np.clip(.24+.84*sun,0,1)[:,None]
        rock = np.clip((z-1650)/900,0,1)[:,None]
        shade = np.array([17,46,47])+rock*np.array([33,14,24])
        highlight = np.array([147,151,92])+rock*np.array([103,78,111])
        grain = rng.normal(0,5,len(r))[:,None]
        base = shade+tone*(highlight-shade)+grain
        mist = (1-np.exp(-depth/23000))[:,None]
        haze = np.array([157,187,196])+mist*np.array([80,37,9])
        result[c,left+r,:] = np.clip(base*(1-mist)+haze*mist,0,255)
    return Image.fromarray(result)


def observations(s, targets, height):
    x,y = s['easting'],s['northing']
    eye = float(height(np.array([x]),np.array([y]))[0])+1.7
    records=[]
    for n,(tx,ty) in enumerate(targets):
        distance = hypot(tx-x,ty-y)
        t = np.linspace(0,1,int(np.ceil(distance/STEP))+1)
        ground = height(x+t*(tx-x),y+t*(ty-y))
        margin = clearance(ground,t,distance,eye-1.7,ground[-1])
        clear = bool((margin[1:-1]>0).all())
        if clear != (n in s['comparison']):
            raise ValueError('Rounded observer changes classification')
        # Show the actual curved-Earth section, preserving the largest obstruction in each interval.
        apparent = ground-(t*distance)**2/(2*RADIUS)
        extremes = [int(chunk[margin[chunk].argmin()]) for chunk in np.array_split(np.arange(1,len(t)-1),160)]
        samples = [0,*extremes,len(t)-1]
        records.append(dict(bearing=round(degrees(atan2(tx-x,ty-y)),3),
                            angle=round(degrees(atan2(apparent[-1]-eye,distance)),4),
                            km=round(distance/1000,2),clear=clear,
                            obstruction=round(max(0,-float(margin.min())),4),
                            section=[[round(float(t[k]),5),round(float(apparent[k]),1)] for k in samples]))
    return dict(eye=round(eye,1),targets=records)


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--audit-only',action='store_true')
    opts = args.parse_args()
    OUT.mkdir(exist_ok=True)
    pilot = json.loads((ROOT/'data/visibility.json').read_text())
    height = copernicus()
    g = None if opts.audit_only else grid(height)
    for route_id in (1,0,2,3):
        for s in pilot['routes'][route_id]['samples']:
            name = f"{route_id}-{s['km']}"
            record = observations(s,pilot['locations'],height)
            record['centre'] = round(degrees(atan2(396000-s['easting'],4992000-s['northing'])),3)
            if g is not None:
                image = frame(g,s['easting'],s['northing'],record['eye'],record['centre'])
                image.save(OUT/f'{name}.webp', quality=86)
            (OUT/f'{name}.json').write_text(json.dumps(record,separators=(',',':'),allow_nan=False)+'\n')
            print(name,'ready',flush=True)


if __name__=='__main__':
    main()
