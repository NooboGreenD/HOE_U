"""Fresh commandlet read-back for W05, including World Partition packages and measured bed."""
import sys,json,math
from pathlib import Path
from collections import Counter
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import verify_west_watershed
import verify_w05_detail
from place_w05_travel import src,read,actors,current,tag
from sculpt_w05_basin import owner,inspect
from survey_w05_basin import survey
life=read(src/'life.json')
travel=read(src/'travel_applied.json')['assets']
shores=read(src/'shores.json') if (src/'shores.json').exists() else []
lights=read(src/'lights.json') if (src/'lights.json').is_file() else dict(rows={},solid=[])
want=set(life)|set(travel)|set(shores)|set(lights['rows'])
cur=current(want)
raw=u.WorldPartitionBlueprintLibrary.get_actor_descs()
ds=raw[1] if isinstance(raw,tuple) else raw
labels=Counter(str(d.get_editor_property('label')) for d in ds)
types=Counter()
for n in want:
    a=cur[n]
    assert labels[n]==1 and a.actor_has_tag(tag),n
    if n in lights['rows']:
        assert isinstance(a,u.PointLight) and a.actor_has_tag('W05_Practical')
        assert abs(a.point_light_component.get_editor_property('intensity')-lights['rows'][n][1])<.1,n
        continue
    if n in lights['solid']:
        assert str(a.static_mesh_component.get_collision_profile_name())=='BlockAll',n
    if n in shores:
        suffix='_Open' if (src/'bank_result.json').exists() else ''
        assert a.static_mesh_component.static_mesh.get_name()=='SM_'+n+suffix
        assert a.static_mesh_component.get_material(0).get_name()=='M_W05_Road'
        continue
    if n in travel:
        assert a.get_package().get_path_name()==travel[n],n
        assert a.static_mesh_component.static_mesh,n
        continue
    cls,pt,yaw,tags,mesh=life[n]
    assert a.get_class().get_name()==cls and all(a.actor_has_tag(k) for k in tags),n
    pos=a.get_actor_location()
    assert math.dist(pt,[pos.x,pos.y,pos.z])<.3,n
    if mesh:
        c=a.get_component_by_class(u.StaticMeshComponent)
        profile='BlockAll' if n in lights['solid'] else 'NoCollision'
        assert c.static_mesh.get_name()=='SM_W05_'+mesh and str(c.get_collision_profile_name())==profile,n
    types[cls]+=1
print('W05_LIFE_VERIFIED',dict(types),len(travel))
land,fam=owner()
pts=sum(read(src/'sculpt.json').values(),[])
err=inspect(land,pts)[0]
assert err<1.1,err
survey(land,'basin.after')
print('W05_SCULPT_VERIFIED',len(pts),err)
(src/'review.json').write_text(json.dumps(dict(rooms=types,travel=len(travel),lights=len(lights['rows']),shores=len(shores),error=err,bed=len(pts)),indent=2))
