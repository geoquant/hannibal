"""Camp screen. No routes or pass locations enter this search. See CAMP-PROTOCOL.md."""
import json
import math
import numpy as np
import rasterio
from PIL import Image
from pyproj import Transformer
from scipy import ndimage as nd
from atlas import ROOT, source
from visibility import copernicus, clearance, STEP

LEFT, TOP, W, H, CELL = 270000, 5088000, 4800, 6800, 30
OUT = ROOT/'data'
GEO = Transformer.from_crs(3064,4326,always_xy=True)


def surface(height):
    grid = np.empty((H,W),'float32')
    cover = np.zeros((H,W),'uint8')
    # Read only the northern/southern strips needed from the two WorldCover tiles.
    maps = []
    for item in json.loads((ROOT/'worldcover.json').read_text()):
        with rasterio.open(source(item)) as f:
            assert f.crs.to_epsg()==4326 and f.width==f.height==36000
            row = 24000 if f.bounds.top==48 else 0
            maps.append((f.bounds.top-row/12000,f.read(1,window=((row,row+12000),(0,24000)))))
    for start in range(0,H,128):
        stop=min(start+128,H)
        x,y = np.meshgrid(LEFT+CELL*(np.arange(W)+.5), TOP-CELL*(np.arange(start,stop)+.5))
        grid[start:stop] = height(x,y)
        lon,lat = GEO.transform(x,y)
        col = np.floor((lon-6)*12000).astype(int)
        for top,tile in maps:
            r=np.floor((top-lat)*12000).astype(int)
            inside=(r>=0)&(r<len(tile))
            cover[start:stop][inside]=tile[r[inside],col[inside]]
    if not cover.all():
        raise ValueError('Incomplete land cover')
    return grid,cover


def relief(h,water):
    # Hypsometric palette; illumination is illustrative.
    dy,dx = np.gradient(h,CELL)
    light=(.6+1.3*dx+1.1*dy)/np.sqrt(1+3*(dx*dx+dy*dy))
    rgb=np.empty((H,W,3),'uint8')
    stops=[0,650,1450,2050,2650,3350,4200]
    palette=[(36,64,56),(43,69,58),(62,87,76),(100,114,98),(149,147,126),(215,211,191),(255,251,242)]
    for i,shades in enumerate(zip(*palette)):
        shade=np.interp(h,stops,shades)+(light-.6)*[74,65,51][i]
        rgb[...,i]=np.clip(shade,9,250)
    rgb[water]=(75,158,172)
    Image.fromarray(rgb).resize((W//2,H//2), Image.Resampling.LANCZOS).save(OUT/'highlands.webp',quality=84)
    # Separate display layer, 60 m mean height rounded to metres. RG decodes
    # linearly so interpolation in WebGL also interpolates elevation in metres.
    def blocks(values):
        return values.reshape(H//2,2,W//2,2)
    z=blocks(h).mean(axis=(1,3))
    shadow=np.zeros_like(z)
    # Directional hill shadows from the NW at an illustrative 23° solar altitude.
    for k in range(1,65):
        obstruction=z[:-k,:-2*k]-z[k:,2*k:]-k*60*math.sqrt(5)*math.tan(math.radians(23))
        np.maximum(shadow[k:,2*k:],obstruction,out=shadow[k:,2*k:])
    metres=np.rint(z).astype('uint16')
    channel=np.clip(nd.gaussian_filter(shadow,.9)*1.5,0,220)
    channel[blocks(water).sum(axis=(1,3))>=2]=255
    texture=np.stack((metres//32,(metres%32)*8,channel),axis=-1).astype('uint8')
    Image.fromarray(texture).save(OUT/'alpine-grid.png')


def patches(h,cover):
    dy,dx=np.gradient(h,CELL)
    elevation=(h>=1600)&(h<=3200)
    gentle=elevation & (dx**2+dy**2<=math.tan(math.radians(10))**2)
    eligible=gentle & ~np.isin(cover,[50,70,80,90])
    labels,n=nd.label(eligible)
    sizes=np.bincount(labels.ravel())
    enough=np.flatnonzero(sizes*CELL**2>=30000)
    border=np.unique(np.r_[labels[:,0],labels[:,-1],labels[0,:],labels[-1,:]])
    keep=np.setdiff1d(enough,border)
    keep=keep[keep!=0]
    boxes=nd.find_objects(labels)
    water=nd.distance_transform_edt(cover!=80)
    stats=dict(cells=h.size,elevation=int(elevation.sum()),gentle=int(gentle.sum()),eligible=int(eligible.sum()),components=n,retained=len(keep))
    print(stats,flush=True)
    sites=[]
    for i in keep:
        a,b=boxes[i-1]
        r,c=np.where(labels[a,b]==i)
        r+=a.start;c+=b.start
        k=np.argmin((r-r.mean())**2+(c-c.mean())**2)
        x,y=int(c[k]),int(r[k]); east,north=LEFT+CELL*(x+.5),TOP-CELL*(y+.5)
        # Encode occupied cells as horizontal spans, not bounding rectangles.
        breaks=np.flatnonzero((np.diff(r)!=0)|(np.diff(c)!=1))+1
        spans=[[int(c[start]),int(r[start]),int(stop-start)] for start,stop in zip(np.r_[0,breaks],np.r_[breaks,len(r)])]
        sites.append(dict(x=x,y=y,alt=round(float(h[y,x])),cells=len(r),water=round(float(water[y,x])*CELL),
                          spans=spans,extent=int(max(np.ptp(c),np.ptp(r)))+1))
    return sites,stats


def xy(sites):
    return (LEFT+CELL*(np.array([s['x'] for s in sites])+.5),TOP-CELL*(np.array([s['y'] for s in sites])+.5))


def saddle(sites,height):
    x,y=xy(sites)
    angles=np.arange(16)*np.pi/8
    # Skip incomplete rings rather than misclassifying edge sites as non-saddles.
    u=x[:,None]+2000*np.sin(angles);v=y[:,None]+2000*np.cos(angles)
    lon,lat=GEO.transform(u,v)
    valid=((lon>6.001)&(lon<7.999)&(lat>44.001)&(lat<45.999)).all(axis=1)
    diff=height(u[valid],v[valid])-height(x[valid],y[valid])[:,None]
    # For every possible axis, the weakest of the four contrasts determines its score.
    score=np.minimum.reduce([-diff,-np.roll(diff,8,axis=1),np.roll(diff,4,axis=1),np.roll(diff,12,axis=1)])
    it=iter(score.max(axis=1))
    for s,ok in zip(sites,valid):
        s['saddle']=math.floor(next(it)) if ok else None


def views(sites,height,targets):
    x,y=xy(sites)
    z=height(x,y)
    for s in sites:s['clear']=[]
    for n,(tx,ty) in enumerate(targets):
        end=height(np.asarray(tx),np.asarray(ty))
        d=np.hypot(x-tx,y-ty)
        steps=np.ceil(d/STEP).astype(int)
        if steps.min()<100:raise ValueError('Unexpected nearby endpoint')
        # Reject obvious obstructions cheaply using a subset of the very same sample indices.
        idx=np.arange(len(sites))
        for fractions in (np.array([.001,.005,.02,.1,.3,.5,.8]),np.arange(1,100)/100):
            if not len(idx):break
            total=steps[idx,None]
            t=np.maximum(1,np.floor(total*fractions))/total
            ground=height(x[idx,None]+t*(tx-x[idx,None]),y[idx,None]+t*(ty-y[idx,None]))
            idx=idx[(clearance(ground,t,d[idx,None],z[idx,None],end)>0).all(axis=1)]
        for i in idx:
            t=np.linspace(0,1,steps[i]+1)[1:-1]
            ground=height(x[i]+t*(tx-x[i]),y[i]+t*(ty-y[i]))
            if (clearance(ground,t,d[i],z[i],end)>0).all():sites[i]['clear'].append(n)


def main():
    height=copernicus()
    h,cover=surface(height)
    sites,stats=patches(h,cover)
    saddle(sites,height)
    # Only the fixed target coordinates from the earlier study are used.
    targets=json.loads((OUT/'visibility.json').read_text())['locations']
    views(sites,height,targets)
    for ha in [3,10,20,40]:
        group=[s for s in sites if s['cells']*.09>=ha]
        print(ha,'ha',len(group),'clear',sum(bool(s['clear']) for s in group),flush=True)
        for threshold in [50,100,150]:
            matches=[s for s in group if s['saddle'] is not None and s['saddle']>=threshold]
            print(' saddle',threshold,len(matches),'clear',sum(bool(s['clear']) for s in matches),flush=True)
    result=dict(left=LEFT,top=TOP,width=W,height=H,cell=CELL,stats=stats,sites=sites)
    (OUT/'camps.json').write_text(json.dumps(result,separators=(',',':'),allow_nan=False)+'\n')
    relief(h,cover==80)
    print('Screen complete',flush=True)


if __name__=='__main__':main()
