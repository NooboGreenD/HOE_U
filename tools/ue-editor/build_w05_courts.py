"""Small-scale settlement PCG in the W05 region."""
from pathlib import Path
import sys,struct,json
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_w05_yards import art,Mesh,butt,src
from build_west_banks import mesh_entry,setprops
from build_w05_forest import Model,rgb,scaled,material
from math import cos,sin,pi
out=art.dest
eal=u.EditorAssetLibrary
def furnish(kind):
    m=Mesh(781)
    if kind=='Bench':
        for y in (-83,83):
            for x in (-19,19):
                m.box('dark',(x,y,16),(12,14,57))
            m.box('wood',(0,y,36),(60,14,11))
        for x in (-14,14):m.box('grey',(x,0,50),(26,227,11))
        m.box('wood',(0,0,20),(9,185,10))
        m.box('dark',(-26,0,90),(9,227,25))
        for y in (-84,84):m.box('wood',(-23,y,63),(10,10,75))
    if kind=='Crates':
        for x,y,z in ((-43,-37,0),(41,-37,0),(0,-37,74)):
            m.box('wood',(x,y,z+37),(79,72,74))
            for s in (-1,1):
                for h in (7,65):
                    m.box('cut',(x,y+36*s,z+h),(84,7,9))
                    m.box('cut',(x+40*s,y,z+h),(7,75,9))
                m.box('grey',(x+40*s,y,z+37),(85,6,9),90,39)
                m.box('iron',(x+29*s,y,z+74),(6,75,3))
        butt(m,27,42,0,38)
        butt(m,-48,42,0,29)
    if kind=='Kegs':
        for x,y in [(-52,44),(-36,-44),(54,-43),(43,44)]:
            butt(m,x,y,0,36)
            m.tube('cut',(x,y,100),(x,y,102),32,32,12)
        m.box('dark',(1,0,109),(169,169,13))
        for y in (-45,45):butt(m,0,y,115,37)
    return m
def paver(seed):
    m=Model(seed)
    color=rgb(*[(114,100,86),(145,125,105),(90,83,74)][seed])
    q=[(-1,-.77),(-.74,-1),(.89,-1),(1,-.75),(1,.81),(.78,1),(-.86,1),(-1,.72)]
    a=[(x*17,y*26,-14) for x,y in q]
    b=[(x*16,y*25,m.r.uniform(3,5)) for x,y in q]
    for j in range(len(a)):
        m.face([a[j-1],a[j],b[j],b[j-1]],scaled(color,.58),(0,0,0))
        m.face([b[j-1],b[j],(0,0,6)],scaled(color,m.r.uniform(.8,1)),(0,0,-12))
    return m
def make():
    spec={'Verge':(.43,.88,179,.91,230,[('Sedge',12),('Wildflower',2),('Heather',1)]),
          'Vegetables':(.58,.88,179,.96,183,[('Greens',8),('Wildflower',1)]),
          'Thicket':(.8,1.36,179,.88,278,[('Heather',3),('Wildflower',2)]),
          'Cargo':(.9,1.06,9,1.,439,[('Kegs',1),('Crates',2)]),
          'Cobbles':(.92,1.,5,.99,174,[('Paver0',4),('Paver1',2),('Paver2',1)]),
          'Bench':(.88,1.,1,1.,245,[('Bench',1)])}
    point_layers('PCG_W05_Dooryards',spec,'court.json','.court')
def point_layers(name,spec,manifest,suffix):
    if eal.does_asset_exist(out+'/'+name):return
    graph=u.AssetToolsHelpers.get_asset_tools().create_asset(name,out,u.PCGGraph,u.PCGGraphFactory())
    assert graph
    setprops(graph,use_hierarchical_generation=False)
    for i,(k,data) in enumerate(json.loads((src/manifest).read_text()).items()):
        lo,hi,deg,ratio,end,types=spec[k]
        pts=[]
        for j,(x,y,z,yaw) in enumerate(struct.iter_unpack('<ffff',(src/(k+suffix)).read_bytes())):
            p=u.PCGPoint()
            t=u.Transform(u.Vector(x,y,z))
            t.rotation=u.Rotator(yaw=yaw).quaternion()
            p.transform=t
            p.seed=55131+i*131+j*65137
            p.density=1.
            pts.append(p)
        assert len(pts)==data['count']
        a,c=graph.add_node_of_type(u.PCGCreatePointsSettings)
        setprops(c,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=pts)
        b,c=graph.add_node_of_type(u.PCGSelectPointsSettings)
        setprops(c,ratio=ratio,seed=52130+i)
        v,c=graph.add_node_of_type(u.PCGTransformPointsSettings)
        setprops(c,seed=4377+i,rotation_min=u.Rotator(yaw=-deg),rotation_max=u.Rotator(yaw=deg),
                 scale_min=u.Vector(lo,lo,lo),scale_max=u.Vector(hi,hi,hi),uniform_scale=True)
        s,c=graph.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
        c.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
        entries=[mesh_entry(out+'/SM_W05_'+n,w,end,k in ('Bench','Cargo','AlderEdge','Deadfall')) for n,w in types]
        setprops(c.get_editor_property('mesh_selector_parameters'),mesh_entries=entries)
        setprops(c,seed=5547+i)
        seq=[a,b,v,s]
        for j,node in enumerate(seq):
            node.set_node_position(171+370*j,i*251)
            setprops(node,node_title=k+[' - Site',' - Coverage',' - Variation',' - Mesh'][j])
            if j:assert graph.add_edge(seq[j-1],'Out',node,'In')
    graph.force_notification_for_editor()
    assert eal.save_loaded_asset(graph,False)
    print('W05_GRAPH',name,len(graph.get_editor_property('nodes')))
if __name__=='__main__':
    for k in ('Bench','Crates','Kegs'):
        if not eal.does_asset_exist(out+'/SM_W05_'+k):art.publish(k,furnish(k))
    for j in range(3):paver(j).publish('Paver'+str(j),{False:material(False)})
    make()
