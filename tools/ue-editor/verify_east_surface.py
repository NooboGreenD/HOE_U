"""Read-only check in a fresh UE commandlet after saving the Eastern actors."""
import json
import struct
from pathlib import Path
import unreal as u

src=Path(__file__).resolve().parents[2]/'HOE/Saved/EastSurface'
places={p['name']:p for p in json.loads((src/'places.json').read_text())}
rows={r['code']:r for r in json.loads((src/'surface.json').read_text())}
groves=json.loads((src/'groves.json').read_text())
precincts={'E10_Valt_Streets':('E10_Valt','SM_Valt_Streets')}
precincts.update({'E06_Pier_%02d'%i:('E06_Oko_%02d'%i,'SM_Oko_Pier_%02d'%i) for i in range(1,17)})
rural={p['name']:p for p in json.loads((src/'districts.json').read_text())}
names=set(places)|set(precincts)|set(rural)|{c+s for c in rows for s in ('_Terrain','_Groves')}
assert len(names)==64+len(rural)
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/HOE/Maps/Province_West')
wp=u.WorldPartitionBlueprintLibrary
raw=wp.get_actor_descs()
ds=raw[1] if isinstance(raw,tuple) else raw
labels=[str(d.get_editor_property('label')) for d in ds]
sel=[d for d,n in zip(ds,labels) if n in names]
assert len(sel)==len(names), (len(sel),names-set(labels))
wp.load_actors([d.get_editor_property('guid') for d in sel])
live={a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
assert not names-set(live),names-set(live)
report=dict(world_actors=len(labels),east_actors=len(names),instances=0,groups=0,trees=0,rocks=0,
    other_counts={prefix:sum(n.startswith(prefix) for n in labels) for prefix in
    ['P0_','Ferry_','AirMast_','Airship_','E09_HarbourGround','E16_FloatingProvince','RailNetwork_West','Station_']})
assets=['SM_West_SpruceMid_A','SM_West_OakMid_B','SM_Ashwood_Rock_A']
def match(v,xyz):
    assert max(abs(p-q) for p,q in zip((v.x,v.y,v.z),xyz))<1,(v,xyz)
for n in sorted(names):
    a=live[n]
    c=n[:3]
    assert not a.get_editor_property('is_spatially_loaded'), n
    tag='HOE_East_Surface' if n.endswith('_Terrain') else 'HOE_East_Details'
    if n in rural:
        tag='HOE_East_Rural'
    assert a.actor_has_tag('HOE_East_Precincts' if n in precincts else tag),n
    if n.endswith('_Groves'):
        comps=a.get_components_by_class(u.HierarchicalInstancedStaticMeshComponent)
        assert len(comps)==3,n
        for comp in comps:
            i=assets.index(comp.static_mesh.get_name())
            k=c+'_'+str(i)
            count=comp.get_instance_count()
            if i<2 and c+'_PCG_Vegetation' in live:
                assert count==0 and live[c+'_PCG_Vegetation'].actor_has_tag('HOE_East_PCG')
                continue
            assert count==groves[k],(k,count,groves[k])
            data=(src/(k+'.inst')).read_bytes()
            for j in (0,count//2,count-1):
                match(comp.get_instance_transform(j,True).translation,struct.unpack_from('<3f',data,j*20))
            report['instances']+=count
            report['trees' if i<2 else 'rocks']+=count
            report['groups']+=1
    else:
        comp=a.static_mesh_component
        sm=comp.static_mesh
        r=places[precincts[n][0]] if n in precincts else places.get(n,rural.get(n,rows[c]))
        match(a.get_actor_location(),(r['x'],r['y'],r.get('z',0)))
        assert abs((a.get_actor_rotation().yaw-r.get('yaw',0)+180)%360-180)<.1,n
        assert comp.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION,n
        assert sm.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE,n
        if n in rural:
            assert sm.get_name()=='SM_East_'+r['kind']
        elif n in precincts:
            assert sm.get_name()==precincts[n][1]
        elif n in places:
            assert sm.get_name()==('SM_Valt_Rings' if n=='E10_Valt' else 'SM_Oko_Chapel')
        else:
            assert sm.get_name()=='SM_'+n and sm.get_material(0).get_name()=='M_EastTerrain'
report['terrain']=len(rows)
report['landmarks']=len(places)
report['precincts']=len(precincts)
report['rural']=len(rural)
report['by_province']={k:sum(n[:3]==k for n in names) for k in rows}
(src/'verified.json').write_text(json.dumps(report,indent=2))
print('EAST_VERIFY',report)
