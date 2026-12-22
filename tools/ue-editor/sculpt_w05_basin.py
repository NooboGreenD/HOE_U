"""Apply measured W05 bed corrections with the project's native Landscape sculptor.
Only save external packages belonging to the existing western landscape.
"""
import sys,traceback,re
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
if __name__=='__main__':
    assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/HOE/Maps/Province_West')
from place_w05_detail import world,actors,read,src,commit,dirty,editor
import json
lib=u.HoeWorldBuilderLibrary
def owner():
    land,=[a for a in actors.get_all_level_actors() if isinstance(a,u.Landscape) and a.get_actor_location().x<0]
    family={a.get_package().get_path_name():a for a in lib.landscape_family(land)}
    assert len(family)==225
    return land,family
def shape(points):
    grid=u.HoeLandscapeGrid()
    for k,v in dict(coarse_x=2563,coarse_y=2311,upsample=3,quad_cm=800,origin=u.Vector2D(-4132800,-4132800),proxy_components=4).items():
        grid.set_editor_property(k,v)
    lines=[]
    for x,y,z,_ in points:
        assert x%800==0 and y%800==0 and -1300000<x<1920000 and -1160000<y<1100000
        c=u.HoeCarveLine()
        c.set_editor_property('points',[u.Vector(x-1,y,z),u.Vector(x+1,y,z)])
        c.set_editor_property('half_width_cm',3)
        c.set_editor_property('slope_cm',2)
        lines.append(c)
    assert lib.shape_landscape(world,'/Game/HOE/Art/Environment/Ashwood/Materials/LI_Track',grid,lines,[])
def inspect(land,pts):
    vals=lib.sample_saved_landscape(land,[u.Vector2D(x,y) for x,y,z,old in pts])
    assert len(vals)==len(pts)
    return max(abs(z-v) for (_,_,z,_),v in zip(pts,vals)),max(min(abs(z-v),abs(old-v)) for (_,_,z,old),v in zip(pts,vals))
def run():
    land,fam=owner()
    before=dirty()
    assert not set(fam).intersection(before)
    chunks=read(src/'sculpt.json')
    points=sum(chunks.values(),[])
    assert inspect(land,points)[1]<1.1,'The current landscape differs from the survey'
    print('W05_BASIN_BEFORE',len(points),len(chunks),len(before))
    done=[]
    for k,v in sorted(chunks.items(),key=lambda kv:kv[0]!='11_10'):
        if inspect(land,v)[0]<1.1:continue
        shape(v)
        yield
        for n in range(60):
            if inspect(land,v)[0]<1.1:break
            yield
        assert inspect(land,v)[0]<1.1,(k,inspect(land,v))
        done.append(k)
        print('W05_CUT',k,len(v),len(done))
        yield
    err=inspect(land,points)
    assert err[0]<1.1
    needed=set()
    for x,y,z,_ in points:
        for i in (-1600,0,1600):
            for j in (-1600,0,1600):
                needed.add('%d_%d'%((x+i+4132800)//403200,(y+j+4132800)//403200))
    packs=set()
    for k in (dirty()-before)&set(fam):
        tile=re.search(r'_504_(\d+_\d+)',fam[k].get_name())
        if tile and tile[1] in needed:packs.add(k)
    assert len(packs)==len(needed)
    print('W05_SCULPT_PACKS',len(packs),err)
    commit([fam[k] for k in packs],before)
    (src/'sculpted.json').write_text(json.dumps(dict(samples=len(points),error=err[0],packages=sorted(packs)),indent=2))
    print('W05_BASIN_SAVED',len(packs),err[0],list(dirty()-before)[:5])
def install(task):
    it=task()
    def step(dt):
        if it.gi_running or editor.is_in_play_in_editor():return
        try:next(it)
        except StopIteration:u.unregister_slate_post_tick_callback(handle)
        except Exception:
            u.unregister_slate_post_tick_callback(handle)
            u.log_error(traceback.format_exc())
    handle=u.register_slate_post_tick_callback(step)
if __name__=='__main__':
    # Native terrain edits trigger a full landscape flush, including editor autosaves.
    # Keep these edits outside the interactive Slate tick. A saved survey is the source of truth.
    assert '-run=pythonscript' in u.SystemLibrary.get_command_line().lower()
    assert not (src/'sculpted.json').exists(),'W05 bed already saved'
    for _ in run():pass
