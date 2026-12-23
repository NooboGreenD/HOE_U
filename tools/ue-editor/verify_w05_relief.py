"""Save re-fitted preview bounds and sample PCG cells on the W05 high point."""
from pathlib import Path
import sys,importlib
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import city_landings
importlib.reload(city_landings)
if __name__=='__main__':
    from place_w05_travel import actors,dirty,commit,read,src
    pending=dirty()
    preview=read(src.parent/'ET40'/'preview.json')
    keep=[]
    revised={'SM_ET20_City_'+name+'_Hull' for name in ('Library','Market','Rows','Sleeper','Habitat')}
    for a in actors.get_all_level_actors():
        if not a.actor_has_tag('ET20_Preview') or a.get_package().get_path_name() not in pending:continue
        row=preview[int(a.get_actor_label().split('_')[2])]
        if row[0] not in revised or a.static_mesh_component.static_mesh.get_name()!=row[0]:continue
        if (a.get_actor_location()-u.Vector(*row[1])).length()>.5:continue
        if abs(a.get_actor_rotation().yaw-row[2])>.01 or abs(a.get_actor_scale3d().x-row[3])>.001:continue
        keep.append(a)
    if keep:commit(keep,pending-{a.get_package().get_path_name() for a in keep})
    print('ET20_DISPLAY_BOUNDS',len(keep),list(dirty())[:9])
    city_landings.verify_slope()
