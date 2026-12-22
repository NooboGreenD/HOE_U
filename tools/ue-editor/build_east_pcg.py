"""Native PCG graphs. Points use the triangulated terrain. Selection, variation and weighted meshes run in UE."""
import json,sys,struct
from pathlib import Path
import unreal as u
src=Path(__file__).resolve().parents[2]/'HOE/Saved/EastSurface'
manifest=json.loads((src/'pcg.json').read_text())
dest='/Game/HOE/World/East/PCG'
eal=u.EditorAssetLibrary
if not eal.does_directory_exist(dest):eal.make_directory(dest)
W='/Game/HOE/Art/Environment/West/Meshes/SM_West_'
A='/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_'
layers=[
    ('Fir',.92,.75,1.52,3500,20,[(W+'Spruce_A',4),(W+'Spruce_B',3),(W+'Spruce_C',3)]),
    ('Oak',.92,.81,1.56,3100,18,[(W+'Oak_A',5),(W+'Oak_B',3),(W+'Oak_C',2)]),
    ('Canopy',.95,.79,1.25,7300,38,[]),
    ('Shrubs',.86,.72,1.65,860,6,[(W+'Shrub',4),(A+'Shrub',4),(W+'SpruceSapling',1)]),
    ('Grass',.94,.97,2.1,310,4,[(A+'Grass',3),('/Game/HOE/World/East/Landmarks/SM_East_Meadow',9)]),
    ('Reeds',.90,.84,1.55,720,8,[(A+'Reeds',3),(W+'ReedPatch',6),(W+'Reeds',2)])]
def put(obj,**kw):
    for k,v in kw.items():obj.set_editor_property(k,v)
    return obj


def grass():
    sys.path.insert(0,str(Path(__file__).parent))
    from build_east_landmarks import base,publish,mats
    import math
    mats['sage']=u.load_asset('/Game/HOE/Art/Environment/West/Materials/MI_West_MeadowGrass')
    mats['leaf']=u.load_asset('/Game/HOE/Art/Environment/West/Materials/MI_West_OakLeaf')
    mats['straw']=u.load_asset('/Game/HOE/Art/Environment/Ashwood/Materials/MI_Dress_DryGrass')
    m=base.Mesh(913)
    for i in range(84):
        t=m.rng.random()*math.tau
        r=m.rng.uniform(0,119)
        x,y=r*math.cos(t),r*math.sin(t)
        h=m.rng.uniform(31,83)*(1-.26*r/119)
        k=m.rng.choice(['sage','sage','sage','leaf','straw'])
        nx,ny=math.cos(t)*6,math.sin(t)*6
        tri=[(x+ny,y-nx,-22),(x-ny,y+nx,-22),(x+nx*3+9,y+ny*3,h)]
        for sign in (-1,1):
            m.face(k,tri,(x+sign*nx,y+sign*ny,-20))
    for part in m.parts.values():part[1][:]=[(0,0,1)]*len(part[0])
    publish('SM_East_Meadow',m)


def descriptor(path,end,shadow):
    mesh=u.load_asset(path)
    assert mesh,path
    d=put(u.PCGSoftISMComponentDescriptor(),static_mesh=mesh,cast_shadow=shadow,can_ever_affect_navigation=False,
          affect_dynamic_indirect_lighting=False,affect_distance_field_lighting=False,
          instance_start_cull_distance=end*84,instance_end_cull_distance=end*100)
    body=put(d.get_editor_property('body_instance'),collision_profile_name='NoCollision')
    return put(d,body_instance=body)


def canopy(k):
    w=[95,44,74,57,90,30,7,30,58,27,22,9,65,21,94][k-1]
    return [('/Game/HOE/World/East/Landmarks/SM_East_'+name,weight) for name,weight in zip(
        ['PineRidge','PineGlade','OakRidge','OakGlade'],[w,w,100-w,100-w])]


def samples_for(k,i):
    key='E%02d_'%k+layers[i][0]
    sink=layers[i][5]
    coords=(src/(key+'.pcg')).read_bytes()
    samples=[]
    for j,(x,y,z) in enumerate(struct.iter_unpack('<fff',coords)):
        point=u.PCGPoint()
        point.transform=u.Transform(u.Vector(x,y,z-sink))
        point.density=1.
        point.seed=103909*j%213497911+997*k+89*i
        samples.append(point)
    assert len(samples)==manifest[key]
    return samples


def build(k):
    code='E%02d'%k
    name='PCG_'+code+'_Vegetation'
    path=dest+'/'+name
    assert not eal.does_asset_exist(path),path
    g=u.AssetToolsHelpers.get_asset_tools().create_asset(name,dest,u.PCGGraph,u.PCGGraphFactory())
    assert g
    put(g,use_hierarchical_generation=False)
    for i,(label,ratio,lo,hi,end,sink,models) in enumerate(layers):
        key=code+'_'+label
        if key not in manifest: continue
        samples=samples_for(k,i)
        source,s=g.add_node_of_type(u.PCGCreatePointsSettings)
        put(s,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=samples)
        choose,c=g.add_node_of_type(u.PCGSelectPointsSettings)
        put(c,ratio=ratio,seed=7717+14*k+i)
        vary,v=g.add_node_of_type(u.PCGTransformPointsSettings)
        put(v,rotation_min=u.Rotator(roll=0,pitch=0,yaw=-179.99),rotation_max=u.Rotator(roll=0,pitch=0,yaw=179.99),
            scale_min=u.Vector(lo,lo,lo),scale_max=u.Vector(hi,hi,hi),uniform_scale=True,seed=845+k+i)
        spawn,b=g.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
        b.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
        if label=='Canopy':
            models=canopy(k)
        entries=[put(u.PCGMeshSelectorWeightedEntry(),descriptor=descriptor(mesh,end,i<3),weight=weight) for mesh,weight in models]
        put(b.get_editor_property('mesh_selector_parameters'),mesh_entries=entries)
        put(b,seed=1907+i+153*k)
        nodes=[source,choose,vary,spawn]
        for j,node in enumerate(nodes):
            node.set_node_position(180+360*j,270*i)
            put(node,node_title=label+[' - Terrain samples',' - Density',' - Variation',' - Meshes'][j])
            if j:g.add_edge(nodes[j-1],'Out',node,'In')
    g.force_notification_for_editor()
    assert len(g.get_editor_property('nodes'))==24
    assert eal.save_loaded_asset(g,False)
    print('EAST_GRAPH_BUILT',code)


if __name__=='__main__':
    if not eal.does_asset_exist('/Game/HOE/World/East/Landmarks/SM_East_Meadow'):grass()
    for k in [9]+[i for i in range(1,16) if i!=9]:
        if not eal.does_asset_exist(dest+'/PCG_E%02d_Vegetation'%k):
            build(k)
