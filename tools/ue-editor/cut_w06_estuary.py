
"""Run from the Unreal console via DEFER outside Slate and PIE."""
import sys,json,time,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from violet_sites import src
from sculpt_w05_basin import owner,lib,world,shape,inspect,commit,dirty,editor,u
def cut():
    assert not editor.is_in_play_in_editor() and world.get_name()=='Province_West'
    points=json.loads((src/'wild_delta.json').read_text())['cut']
    assert 180<len(points)<382
    for x,y,z,h in points:
        assert -868800<=x<=-840000 and 957000<y<1010000 and ((x+4132800)//403200,(y+4132800)//403200)==(8,12)
        assert z<h and h-z<535
    land,fam=owner()
    key,=[k for k,a in fam.items() if '_504_8_12_' in a.get_name()]
    assert key.endswith('9H4IUS2W5L4H5Y9FDA39P1')
    before=dirty()
    # Read-only sampling flags every loaded proxy in UE 5.8. Save only the surveyed delta tile.
    assert not before,'Do not sculpt over an unsaved editor session'
    other=[(x,y,z,z)for x,y,z in json.loads((src/'wild_probe.json').read_text())if (x,y) not in {(a,b)for a,b,*_ in points}]
    assert inspect(land,other)[0]<1.,'landscape changed outside plan'
    err=inspect(land,points)
    print('FEN_DEFERRED',key,len(points),err)
    assert err[1]<1.
    def clear_reads():
        # Only the target proxy was edited. Sampling touched the other heights read-only.
        assets=u.get_editor_subsystem(u.EditorAssetSubsystem)
        for k in (dirty()-before)&set(fam):
            if k!=key:assert assets.set_dirty_flag(fam[k],False)
    if err[0]<1. and (src/'wild_cut.json').exists():
        clear_reads()
        if key in dirty():assert u.get_editor_subsystem(u.EditorAssetSubsystem).set_dirty_flag(fam[key],False)
        return
    p=src.parents[1]/'Content'/(key[6:]+'.uasset')
    bk=src/'BeforeCut'/p.name
    bk.parent.mkdir(exist_ok=True)
    if not bk.exists():shutil.copy2(p,bk)
    if err[0]>1.:shape(points)
    err=inspect(land,points)
    print('FEN_CARVED',len(points),err)
    assert err[0]<1. and inspect(land,other)[0]<1.
    commit([fam[key]],before)
    clear_reads()
    (src/'wild_cut.json').write_text(json.dumps(dict(package=key,n=len(points),error=err[0])))
    print('FEN_RIVERBED_SAVED',key)
if __name__=='__main__':cut()

