"""Shape only the surveyed western promontory. Run via DEFER while the editor is idle."""
from pathlib import Path
import sys,json,shutil
sys.path.insert(0,str(Path(__file__).parent))
from violet_sites import src
from sculpt_w05_basin import owner,lib,world,inspect,commit,dirty,editor,u
def elevate():
    assert not editor.is_in_play_in_editor() and world.get_name()=='Province_West'
    survey=json.loads((src/'cape_grade.json').read_text())
    land,fam=owner();before=dirty()
    key,=[k for k,a in fam.items() if '_504_6_11_' in a.get_name()]
    assert key.endswith('QAMOIJG5OMKKVYGI142Y6W') and not before,len(before)
    pts=json.loads((src/'moor_grade.json').read_text())
    assert len(pts)==95
    for x,y,z,h in pts:
        assert x%800==0 and y%800==0 and -1361000<x<-1338000 and 608000<y<631300
        assert h>=-4465 and 0<abs(z-h)<590 and -1353000<x<=-1344000 and 613600<=y<=625600 and ((x+4132800)//403200,(y+4132800)//403200)==(6,11)
    footprint={(x,y)for x,y,*_ in pts}
    raised={(x,y):z for x,y,z,_ in survey['delta']}
    check=[(x,y,raised.get((x,y),h),raised.get((x,y),h))for x,y,h in survey['pts']if (x,y)not in footprint]
    def finish_read():
        assets=u.get_editor_subsystem(u.EditorAssetSubsystem)
        for k in (dirty()-before)&set(fam):assert assets.set_dirty_flag(fam[k],False)
    try:
        deviation=inspect(land,pts)
        print('MOOR_SAMPLES',deviation,len(pts))
        assert deviation[1]<.9 and inspect(land,check)[0]<.9
    finally:finish_read()
    if deviation[0]<.9:return
    assert not dirty()
    p=src.parents[1]/'Content'/(key[6:]+'.uasset')
    bk=src/'MoorBefore'/p.name
    bk.parent.mkdir(exist_ok=True)
    if not bk.exists():shutil.copy2(p,bk)
    grid=u.HoeLandscapeGrid()
    for k,v in dict(coarse_x=2563,coarse_y=2311,upsample=3,quad_cm=800,origin=u.Vector2D(-4132800,-4132800),proxy_components=4).items():grid.set_editor_property(k,v)
    lines=[]
    for x,y,z,h in pts:
        c=u.HoeCarveLine()
        c.set_editor_property('points',[u.Vector(x-1,y,z),u.Vector(x+1,y,z)])
        c.set_editor_property('half_width_cm',3)
        c.set_editor_property('slope_cm',2)
        lines.append(c)
    assert lib.shape_landscape(world,'/Game/HOE/Art/Environment/Ashwood/Materials/LI_Track',grid,lines,[])
    err=inspect(land,pts)[0];out=inspect(land,check)[0]
    assert err<.9 and out<.9,(err,out)
    commit([fam[key]],before)
    finish_read()
    (src/'moor_raised.json').write_text(json.dumps(dict(package=key,n=len(pts),error=err,out=out)))
    print('MOOR_RAISED',len(pts),err,out,dirty())
if __name__=='__main__':elevate()


