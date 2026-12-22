"""Build the western escarpments and six independent riparian PCG graphs."""
from pathlib import Path
import sys,json,struct
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_west_watershed import build,src,dest,eal

def setprops(obj,**kwargs):
    for k,v in kwargs.items():obj.set_editor_property(k,v)
    return obj

W='/Game/HOE/Art/Environment/West/Meshes/SM_West_'
A='/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_'
def species(code,key):
    if key=='Grove':
        if code=='W01':return [(W+'Spruce_A',4),(W+'Spruce_B',3),(W+'Spruce_C',3)]
        if code.startswith('W05'):return [(A+'Larch_A',4),(A+'Larch_B',3),(A+'Larch_C',3),(A+'LarchDead',1)]
        return [(W+'Oak_A',3),(W+'Oak_B',5),(W+'Oak_C',2)]
    if key=='Reeds':return [(A+'Reeds',3),(W+'ReedPatch',4),(W+'Reeds',3)]
    if key=='Rushes':return [(A+'Grass',6),(W+'Heather_A',2 if code=='W06' else 1)]
    return [(W+'Shrub',4),(A+'Shrub',5),(W+('Heather_B' if code=='W06' else 'SpruceSapling'),2)]

def mesh_entry(path,weight,end,shadow):
    mesh=u.load_asset(path)
    assert mesh,path
    d=setprops(u.PCGSoftISMComponentDescriptor(),static_mesh=mesh,can_ever_affect_navigation=False,
               cast_shadow=shadow,affect_dynamic_indirect_lighting=False,affect_distance_field_lighting=False,
               instance_start_cull_distance=end*82,instance_end_cull_distance=end*100)
    body=setprops(d.get_editor_property('body_instance'),collision_profile_name='NoCollision')
    setprops(d,body_instance=body)
    return setprops(u.PCGMeshSelectorWeightedEntry(),descriptor=d,weight=weight)

def graph(code,rows):
    name='PCG_'+code+'_Riverbanks'
    if eal.does_asset_exist(dest+'/'+name):return
    g=u.AssetToolsHelpers.get_asset_tools().create_asset(name,dest,u.PCGGraph,u.PCGGraphFactory())
    assert g
    setprops(g,use_hierarchical_generation=False)
    for i,r in enumerate(rows):
        label=r['layer']
        sink,end,lo,hi,ratio={'Grove':(25,3900,.76,1.42,.94),'Reeds':(6,1230,.82,1.72,.94),
              'Rushes':(6,731,1.2,2.4,.91),'Shrubs':(12,1680,.71,1.56,.84)}[label]
        seed=5717+int(code[1:3])*47+i
        samples=[]
        data=(src/(code+'_'+label+'.pcg')).read_bytes()
        for j,(x,y,z) in enumerate(struct.iter_unpack('<fff',data)):
            p=u.PCGPoint()
            p.transform=u.Transform(u.Vector(x,y,z-sink))
            p.density=1.
            p.seed=seed+j*17929
            samples.append(p)
        assert len(samples)==r['n']
        points,c=g.add_node_of_type(u.PCGCreatePointsSettings)
        setprops(c,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=samples)
        select,q=g.add_node_of_type(u.PCGSelectPointsSettings)
        setprops(q,ratio=ratio,seed=seed)
        vary,v=g.add_node_of_type(u.PCGTransformPointsSettings)
        setprops(v,rotation_min=u.Rotator(yaw=-179.99),rotation_max=u.Rotator(yaw=179.99),
                 scale_min=u.Vector(lo,lo,lo),scale_max=u.Vector(hi,hi,hi),uniform_scale=True,seed=seed+11)
        spawn,b=g.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
        b.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
        entries=[mesh_entry(m,w,end,i==0) for m,w in species(code,label)]
        setprops(b.get_editor_property('mesh_selector_parameters'),mesh_entries=entries)
        setprops(b,seed=seed+31)
        nodes=[points,select,vary,spawn]
        for j,node in enumerate(nodes):
            node.set_node_position(210+363*j,i*259)
            setprops(node,node_title=label+[' - River margin',' - Density',' - Scale and yaw',' - Species'][j])
            if j:g.add_edge(nodes[j-1],'Out',node,'In')
    g.force_notification_for_editor()
    assert len(g.get_editor_property('nodes'))==16
    assert eal.save_loaded_asset(g,False)
    print('WEST_GRAPH',code)

if __name__=='__main__':
    for code,rows in json.loads((src/'banks.json').read_text()).items():graph(code,rows)
    build('relief')
