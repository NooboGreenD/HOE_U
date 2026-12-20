"""Reconstruct East XY from ref-04. Run outside Unreal with Python, numpy, Pillow.
Usage: python compile_regions.py <repo> <new output directory>. No Unreal dependency.
"""
from pathlib import Path
import hashlib, json, re, sys, zlib
from collections import Counter
import numpy as np
from PIL import Image

def require(test, detail):
    if not test:
        raise ValueError(detail)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def compile_regions(root, out):
    """Export row-major uint8 rasters with zlib compression and their UE transform."""
    src = root / 'docs/assets/maps/provinces'
    meta = json.loads((src/'provinces.json').read_text(encoding='utf-8'))
    require(meta['scale'] == 4 and meta['canvas_px'] == [6172,3116], 'Unexpected atlas projection')
    atlas = meta['provinces']
    ids = ['sea'] + [p['id'] for p in atlas]
    east = [f'E{i:02}' for i in range(1,16)]
    require(ids[7:] == east and len(set(ids)) == 22, 'Unexpected atlas IDs')
    with Image.open(src/'province_ids.png') as im:
        require(im.mode=='L' and list(im.size)==meta['canvas_px'], 'Invalid index image')
        master = np.asarray(im)
    require(master.max() == 21, 'Invalid province index')
    layout = np.zeros_like(master)
    names = {}
    canonical = (root/'docs/24_cradle_provinces.md').read_text(encoding='utf-8')
    for line in canonical.split('### 1.3 ',1)[1].split('## 2.',1)[0].splitlines():
        if re.match(r'^\| E\d\d \|',line):
            cols = [s.strip().replace(' [канон]', '') for s in line.strip('|').split('|')]
            names[cols[0]] = dict(zip(['name','center','other','features','landmarks'], cols[1:]))
    require(set(names)==set(east)-{'E09'}, 'Missing approved names')
    names['E09'] = {'name':'Мглистое Поморье','center':'Мглистая Пристань'}
    ref_dir = root/'docs/assets/references'
    refs = sorted(f.relative_to(root).as_posix() for f in ref_dir.glob('ref-*-e??-*') if f.is_file())
    if not refs and (Path(__file__).parent/'sources.json').is_file():
        refs = sorted(pair[0] for pair in json.loads((Path(__file__).parent/'sources.json').read_text(encoding='utf-8'))['references'])
    rows, inputs = {}, {}
    xmin,ymin = meta['canvas_px']
    xmax=ymax=0
    # W05 map origin from province_w05.py. Scale is 2.5924 km per ref-04 pixel at 1:24.
    ax,ay = atlas[4]['offset_px']
    ax+=503
    ay+=430
    require(atlas[4]['id']=='W05' and (ax,ay)==(1811,2218),'Different anchor')
    cm = 259240/96
    def xy(x,y):
        return [(x-ax)*cm,(y-ay)*cm]
    for f in [src/'provinces.json',src/'province_ids.png',root/'docs/24_cradle_provinces.md']:
        inputs[f.relative_to(root).as_posix()]=digest(f.read_bytes())
    for i,p in enumerate(atlas[6:],1):
        code = p['id']
        require(p['tile']==code+'.png',code)
        f=src/p['tile']
        inputs[f.relative_to(root).as_posix()] = digest(f.read_bytes())
        with Image.open(f) as im:
            require(im.mode=='RGBA' and list(im.size)==p['size_px'],code+' dimensions')
            mask = np.asarray(im)[:,:,3]>127
        x,y = p['offset_px']
        h,w = mask.shape
        block = layout[y:y+h,x:x+w]
        require(not block[mask].any(),code+' overlap')
        block[mask]=i
        require(np.array_equal(master[y:y+h,x:x+w]==i+6,mask),code+' mask mismatch')
        xmin,ymin,xmax,ymax=min(x,xmin),min(y,ymin),max(x+w,xmax),max(y+h,ymax)
        v,u=np.nonzero(mask)
        refs_i = [r for r in refs if '-'+code.lower()+'-' in r]
        require(len(refs_i) >= (10 if code == 'E09' else 9),code+' references')
        rows[code] = dict(names[code],id=i, action='preserve' if i==9 else 'rebuild',
            tile=p['tile'],offset_px=[x,y],size_px=[w,h],land_pixels=int(mask.sum()),
            limits_cm=[xy(x+int(u.min()),y+int(v.min())),xy(x+int(u.max())+1,y+int(v.max())+1)],
            references=refs_i)
    expected=np.where(master>6,master-6,0)
    require(np.array_equal(layout,expected),'Missing land or out-of-scope write')
    def edge_counts(m):
        c=Counter()
        for a,b in [(m[:,:-1],m[:,1:]),(m[:-1,:],m[1:,:])]:
            j=(a!=b)&(a!=0)&(b!=0)
            for x,y in zip(a[j].tolist(),b[j].tolist()):
                c['/'.join(sorted((east[x-1],east[y-1])))]+=1
        return dict(sorted(c.items()))
    edges=edge_counts(layout)
    require(len(edges)==30,'Changed land borders')
    for code in east:
        rows[code]['neighbors']=sorted(k for pair in edges for k in pair.split('/') if code in pair.split('/') and k!=code)
    require(rows['E09']['neighbors']==['E03','E10','E12'],'Changed E09 adjacency')
    connected={'E09'}
    for unused in east:
        connected.update(k for c in list(connected) for k in rows[c]['neighbors'])
    require(connected==set(east),'Disconnected graph')
    # Align to existing landscape vertices and 126-quad components. Never derive ground Z from RGB.
    sx,sy=xmin-60,ymin-60
    origin=xy(sx,sy)
    def grid(n,base):
        return base+np.arange(n,dtype='int64')*1600*96//259240
    nx,ny=[int(np.ceil((end+60-start)*cm/403200))*252+1 for start,end in ((sx,xmax),(sy,ymax))]
    require((nx,ny)==(4285,4537),'Different Landscape footprint')
    xs,ys=grid(nx,sx),grid(ny,sy)
    def lookup(x,y):
        in_bounds = ((y[:,None] >= 0) & (y[:,None] < layout.shape[0]) &
                     (x[None,:] >= 0) & (x[None,:] < layout.shape[1]))
        return layout[np.ix_(y.clip(0,layout.shape[0]-1),x.clip(0,layout.shape[1]-1))] * in_bounds
    fine=lookup(xs,ys)
    coarse=fine[::6,::6]
    require(set(edge_counts(fine))==set(edges)==set(edge_counts(coarse)), 'Border lost in resampling')
    # Protect the 16 m E09 seam on land and extend by six steps into coastal water.
    guard=(fine==9)
    for k in range(6):
        expanded=guard.copy()
        for dy,dx in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            expanded[1:-1,1:-1]|=guard[1+dy:ny-1+dy,1+dx:nx-1+dx]
        if k:
            expanded&=((fine==0)|guard)
        guard=expanded
    require(np.all(guard[fine==9]),'Unprotected E09 vertex')
    for i,c in enumerate(east,1):
        rows[c]['vertices']=int(np.count_nonzero(fine==i))
        rows[c]['district_samples']=int(np.count_nonzero(coarse==i))
        rows[c]['editable_vertices']=int(np.count_nonzero((fine==i)&~guard))
    out.mkdir(parents=True,exist_ok=False)
    data={'schema':'hoe.east.xy.1','name_source':'docs/24_cradle_provinces.md#1.3','source_sha256':inputs,
          'level':'/Game/HOE/Maps/Province_West','axes':['east','south'],'sea_z_cm':-4500,
          'anchor_px':[ax,ay],'cm_per_px':[259240,96],'origin_cm':origin,
          'regions':rows,'border_edges_px':edges,'land_pixels':int(np.count_nonzero(layout)),
          'e09_guard_vertices':int(guard.sum()),'rasters':{}}
    for name,m,step in [('districts',coarse,9600),('ownership',fine,1600),('e09_guard',guard.astype('uint8'),1600)]:
        raw=m.tobytes(order='C')
        require(m.dtype==np.uint8,'Expected uint8')
        packed=zlib.compress(raw,9)
        require(zlib.decompress(packed)==raw,'Raster roundtrip failed')
        (out/(name+'.u8.z')).write_bytes(packed)
        data['rasters'][name]=dict(width=m.shape[1],height=m.shape[0],step_cm=step,sha256=digest(raw))
    (out/'regions.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print('PASS',data['land_pixels'],'pixels',len(edges),'borders',data['e09_guard_vertices'],'protected vertices',origin)

if __name__=='__main__':
    compile_regions(Path(sys.argv[1]),Path(sys.argv[2]))
