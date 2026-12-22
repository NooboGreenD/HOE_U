"""Prepare the Western landscape survey in saved heightmap coordinates, cm."""
from pathlib import Path
import numpy as np
import west_terrain as w
import west

root = Path(__file__).resolve().parents[2] / 'HOE/Saved/WestSurface'
root.mkdir(parents=True,exist_ok=True)
o = np.array([w.X0,w.Y0])
shape = w.NY*126+1,w.NX*126+1


def sample_grid(t):
    from scipy.ndimage import maximum_filter
    mask = np.zeros(shape,np.uint8)
    for r in t.rivers:
        q = np.array(r)
        for f in [0,.333,.666,1]:
            x,y = np.rint(((q[:-1,:2]*(1-f)+q[1:,:2]*f)-o)/800).astype(int).T
            mask[y,x]=1
    mask=maximum_filter(mask, size=13)
    # Include the shores of Lake Embers, all the charted sea cliffs, and the W05 shard.
    for r in west.CLIFFS+[west.LAKE+west.LAKE[:1]]:
        for p in w.spline([(*t.p.to_ue(*q),0) for q in r],2000):
            x,y=np.rint((np.array(p[:2])-o)/800).astype(int)
            mask[max(0,y-9):y+10,max(0,x-9):x+10]=1
    for p in west.SHARDS:
        x,y=np.rint((np.array(t.p.to_ue(*p))-o)/800).astype(int)
        mask[y-50:y+51,x-50:x+51]=1
    mask[::6,::6]=1
    y,x=np.nonzero(mask)
    pts=(o+800*np.stack((x,y),axis=1)).astype('<i4')
    pts.tofile(root/'xy.bin')
    print('WEST_GRID',len(pts))


if __name__=='__main__':
    import json
    t=w.Terrain()
    sample_grid(t)
    (root/'lines.json').write_text(json.dumps(dict(cm=t.p.cm,rivers=t.rivers,roads=t.roads,rails=list(t.rails.values()))))
    (root/'zone.bin').write_bytes(t.p.zone)
