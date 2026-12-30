"""Fit ground to W06 hill profiles in contiguous rows. Run on the West map only."""
from pathlib import Path
import sys,json,re,shutil,time,math
sys.path.insert(0,str(Path(__file__).parent))
from violet_sites import src
from sculpt_w05_basin import owner,lib,world,inspect,commit,dirty,editor,u
def sample(land,rows):
    vals=lib.sample_saved_landscape(land,[u.Vector2D(x,y)for x,y,*_ in rows])
    assert len(vals)==len(rows)
    return vals
def grid_object():
    o=u.HoeLandscapeGrid()
    for k,v in dict(coarse_x=2563,coarse_y=2311,upsample=3,quad_cm=800,origin=u.Vector2D(-4132800,-4132800),proxy_components=4).items():
        o.set_editor_property(k,v)
    return o
def join(points):
    out=[]
    def push(row):
        if not row:return
        if len(row)==1:
            p=row[0]
            row=[u.Vector(p.x-1,p.y,p.z),u.Vector(p.x+1,p.y,p.z)]
        c=u.HoeCarveLine()
        c.set_editor_property('points',row)
        c.set_editor_property('half_width_cm',3)
        c.set_editor_property('slope_cm',2)
        out.append(c)
    row=[]
    for x,y,z,old in points:
        if row and (row[-1].y!=y or row[-1].x+800!=x):push(row);row=[]
        row.append(u.Vector(x,y,z))
    push(row);return out
def key(x,y):return '%d_%d'%((x+4132800)//403200,(y+4132800)//403200)
def elevate(apply):
    assert not editor.is_in_play_in_editor() and world.get_name()=='Province_West'
    data=json.loads((src/'downs_earth.json').read_text())
    land,fam=owner();before=dirty()
    assert not set(fam).intersection(before)
    assert set(data)<={'7_11','8_11','7_12','8_12','9_11','9_12'}
    points=sum(data.values(),[])
    needed={key(x+i,y+j)for x,y,*_ in points for i in (-1600,0,1600) for j in (-1600,0,1600)}
    tiles={}
    for k,a in fam.items():
        m=re.search(r'_504_(\d+_\d+)',a.get_name())
        if m and m[1]in needed:tiles[m[1]]=k
    assert set(tiles)==needed,(needed,tiles)
    assert all(x%800==0 and y%800==0 and -1355000<x<-356000 and 440000<y<1040000 and math.hypot(x+496877,y-995104)>135000 and -4370<z<19000 and 0<abs(z-old)<7000 for x,y,z,old in points)
    # Verify a second set of controls that will not be edited, including roads,
    # neighboring ridges and all the outer tile seams.
    controls=[(x,y)for x in range(-1304000,-416000,6400)for y in range(472000,1024000,6400)if key(x,y) in needed]
    changed={(x,y)for x,y,*_ in points};controls=[p for p in controls if p not in changed]
    def finish_read():
        assets=u.get_editor_subsystem(u.EditorAssetSubsystem)
        for k in (dirty()-before)&set(fam):assert assets.set_dirty_flag(fam[k],False)
    try:
        vals=sample(land,points+controls)
        err=[(x,y,h,old)for (x,y,z,old),h in zip(points,vals)if not min(abs(h-z),abs(h-old))<.91]
        print('DOWNS_EXPECT',len(points),len(controls),len(err),err[:2],list(tiles))
        report=dict(packages=tiles,unexpected=err,points=len(points),controls=len(controls))
        (src/'downs_check.json').write_text(json.dumps(report))
        if err or not apply:return
        if max(abs(h-z)for (x,y,z,_),h in zip(points,vals))<.91:
            print('DOWNS_ALREADY',len(points));return
    finally:finish_read()
    assert not dirty().intersection(fam)
    bk=src/'DownsBefore';bk.mkdir(exist_ok=True)
    for k in tiles.values():
        p=src.parents[1]/'Content'/(k[6:]+'.uasset')
        if not (bk/p.name).exists():shutil.copy2(p,bk/p.name)
    grid=grid_object()
    # Do not let the landscape editing rectangle include the city.
    for tile,rows in data.items():
        lines=join(rows)
        print('DOWNS_RAISE',tile,len(rows),len(lines))
        assert lib.shape_landscape(world,'/Game/HOE/Art/Environment/Ashwood/Materials/LI_Track',grid,lines,[])
    actual=sample(land,points+controls)
    top=max(abs(h-z)for (x,y,z,_),h in zip(points,actual))
    dev=max(abs(p-q)for p,q in zip(vals[len(points):],actual[len(points):]))
    print('DOWNS_DELTA',top,dev)
    assert top<.92 and dev<.92
    packs=[fam[k]for k in tiles.values()if k in dirty()]
    assert len(packs)>=len(data)
    commit(packs,before);finish_read()
    report.update(maxError=top,drift=dev,packagesWritten=[a.get_package().get_path_name() for a in packs])
    (src/'downs_saved.json').write_text(json.dumps(report))
    print('DOWNS_SCULPTED',len(points),len(packs),top,dev,dirty()-before)
