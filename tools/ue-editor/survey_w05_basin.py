"""Read the actual western landscape around each W05 reach and its drainage divide."""
import unreal as u
from pathlib import Path
import math,array,sys
D=Path(__file__).resolve().parents[2]/'HOE/Saved/W05Detail'
def survey(land,path):
    a=array.array('i')
    a.frombytes((D/'basin.xy').read_bytes())
    with (D/path).open('wb') as f:
        for i in range(0,len(a),240000):
            pts=[u.Vector2D(x,y) for x,y in zip(a[i:i+240000:2],a[i+1:i+240000:2])]
            z=u.HoeWorldBuilderLibrary.sample_saved_landscape(land,pts)
            assert len(z)==len(pts) and all(math.isfinite(h) for h in z)
            f.write(array.array('f',z).tobytes())
    print('W05_BASIN_READ',len(a)//2)
if __name__=='__main__':
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/HOE/Maps/Province_West')
    land,=[a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors() if isinstance(a,u.Landscape) and a.get_actor_location().x<0]
    print('W05_WEST_PROXIES',len(u.HoeWorldBuilderLibrary.landscape_family(land)))
    survey(land,'basin.z')
