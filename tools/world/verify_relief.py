"""Audit an East relief draft or a field joined to the local E09 survey. No Unreal imports.
python verify_relief.py geo terrain [--survey <before-pass directory> --joined <East02 directory>]
"""
from pathlib import Path
import argparse, hashlib, json, math, zlib
import numpy as np
from scipy import ndimage as nd

def check(ok, name):
    if not ok: raise ValueError(name)

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def digest(data):
    return hashlib.sha256(data).hexdigest()

def validate(geo, terrain, survey=None, joined=None):
    info, spec=read(geo/"regions.json"), read(terrain/"terrain.json")
    check(spec["schema"]=="hoe.east.relief.1" and info["origin_cm"]==spec["origin_cm"],"projection")
    check(spec["xy_sha256"]==digest((geo/"regions.json").read_bytes()),"atlas version")
    check(info["sea_z_cm"]==spec["sea_z_cm"]==-4500 and spec["step_cm"]==1600,"datum")
    def load(name):
        data=zlib.decompress((geo/(name+".u8.z")).read_bytes())
        check(digest(data)==info["rasters"][name]["sha256"],name)
        return np.frombuffer(data,"u1").reshape(4537,4285)
    def blob(name,dtype):
        data=zlib.decompress((terrain/name).read_bytes())
        check(digest(data)==spec["blobs"][name]["sha256"],name)
        return np.frombuffer(data,dtype)
    m=load("ownership")
    guard=load("e09_guard")==1
    check(guard.sum()==856472 and guard[m==9].all(),"E09 footprint")
    delta=blob("elevation_delta2.i32le.z","<i4")
    base=np.cumsum(np.cumsum(delta)).astype("<i4").reshape(m.shape)
    check(digest(base.tobytes())==spec["base_sha256"],"base")
    check((base[guard]==0).all(),"unexpected draft data inside E09")
    check((base[(m>0)&~guard]>-4500).all() and (base[(m==0)&~guard]<-4500).all(),"coastline")
    triples=blob("transition.u32le.z","<u4").reshape(-1,3)
    idx,ref,depth=triples.T
    check(len(idx)==len(np.unique(idx))==spec["band_count"],"transition index")
    check(not guard.flat[idx].any() and guard.flat[ref].all(),"transition scope")
    yy,xx=np.unravel_index(idx,m.shape)
    yr,xr=np.unravel_index(ref,m.shape)
    check(np.array_equal(np.rint(np.hypot(yy-yr,xx-xr)*256),depth),"transition distances")
    band=np.zeros(m.shape,bool)
    band.flat[idx]=True
    distance=nd.distance_transform_edt(~guard)
    check(np.array_equal((distance>0)&(distance<=32),band),"transition gaps")
    check(np.array_equal(np.rint(distance.flat[idx]*256),depth),"non-nearest sample")
    del distance
    field=base
    check(bool(survey)==bool(joined),"supply both --survey and --joined")
    if joined:
        z=read(survey/"E09.json")
        check(z["mask"]==info["rasters"]["e09_guard"]["sha256"],"survey registration")
        field=np.fromfile(joined/"East02_Z_cm.f32le","<f4").reshape(m.shape)
        check(np.isfinite(field).all(),"non-finite sample")
        data=(survey/"E09_Z_cm.f32le").read_bytes()
        check(field[guard].tobytes()==data and digest(data)==z["sha256"],"changed E09 samples")
        exterior=~(guard|band)
        check(np.array_equal(base[exterior],field[exterior]),"heights changed outside transition")
        for shift in (-1,1,-4285,4285):
            check(np.abs(field.flat[idx]-field.flat[idx.astype("i8")+shift]).max()<=1600,"steep external seam")
    borders={}
    for axis in (0,1):
        left,right=(np.s_[:-1,:],np.s_[1:,:]) if axis==0 else (np.s_[:,:-1],np.s_[:,1:])
        a,b=m[left],m[right]
        crossings=(a>0)&(b>0)&(a!=b)
        protected=guard[left]&guard[right]
        check(protected[crossings&((a==9)|(b==9))].all(),"unprotected E09 edge")
        for i,j,rise in zip(a[crossings],b[crossings],np.abs(field[left][crossings]-field[right][crossings])):
            key="E%02d/E%02d"%(min(i,j),max(i,j))
            borders[key]=max(float(rise),borders.get(key,0))
    check(set(borders)==set(info["border_edges_px"]) and len(borders)==30,"missing land boundary")
    check(all(v<=1600 for k,v in borders.items() if "E09" not in k),"steep new border")
    def cell(x,y):
        return [round((p-q)/1600) for p,q in zip((x,y),info["origin_cm"])]
    def anchor(x,y):
        at=info["regions"]["E01"]["offset_px"]
        xy=[(p+b-c)*259240/96 for p,b,c in zip([x,y],at,info["anchor_px"])]
        i,j=cell(*xy)
        check(m[j,i]==1,"E01 landmark")
        return field[j,i]/100
    check(min(anchor(96,108),anchor(233,122))>384 and anchor(175,135)<300 and
          anchor(182,338)<350,"E01 crests, gorge and foothills")
    # Sample route centerlines every 8 metres or less. This is a geometric test, not a flight simulation.
    service=read(Path(__file__).with_name("airways.json"))
    for name,p in service["masts"].items():
        x,y=cell(p["x"],p["y"])
        if 0<=x<4285 and 0<=y<4537:check(guard[y,x],"mast outside guard: "+name)
    over_draft=0
    for route in service["lines"]:
        for p,q in zip(route["keys"],route["keys"][1:]):
            n=max(1,math.ceil(math.dist(p[:2],q[:2])/800))
            for step in range(n):
                x,y,z=[a+(b-a)*step/n for a,b in zip(p[:3],q[:3])]
                i,j=cell(x,y)
                if 0<=i<4285 and 0<=j<4537:
                    if not guard[j,i] and not band[j,i]:
                        over_draft+=1
                        check(z>max(-4500,field[j,i]),"airline intersects draft")
                    elif joined:
                        check(z>max(-4500,field[j,i]),"airline intersects joined surface")
    return dict(borders=len(borders),guard_vertices=int(guard.sum()),transition_vertices=len(idx),
                draft_land_vertices=int(((m>0)&~guard).sum()),airway_samples_over_draft=over_draft,
                survey_checked=bool(joined))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("geo","terrain","--survey","--joined"):p.add_argument(name,type=Path)
    print(json.dumps(validate(**vars(p.parse_args())),sort_keys=True))
