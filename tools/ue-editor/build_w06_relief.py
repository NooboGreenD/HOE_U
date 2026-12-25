from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from build_violet_finish import *
def plants(name='PCG_W06_Bends',manifest='meanderplants'):
    if eal.does_asset_exist(dest+'/'+name):return
    g=u.AssetToolsHelpers.get_asset_tools().create_asset(name,dest,u.PCGGraph,u.PCGGraphFactory())
    setprops(g,use_hierarchical_generation=False)
    spec={'Tussock':(.68,1.38,302,[('W05_Sedge',6),('W06_Ling1',2),('W05_Cattails',1),('W06_Buttons',1)]),
          'Gravel':(.43,1.19,412,[('W05_Pebbles',6),('W06_Slate0',3)]),
          'Blackthorn':(.48,1.33,435,[('W06_Briar0',2),('W06_Briar1',3),('W06_Slate1',2)])}
    spec.update(Conifers=(.58,1.27,1200,[('W05_Pine',5),('W05_Pinelet',2),('W05_Sapling',3)]),
                Thorn=(.81,1.94,571,[('W06_Briar0',2),('W06_Briar1',2),('W06_Ling1',3)]),
                Scree=(1.1,3.8,760,[('W06_Slate0',3),('W06_Slate1',2)]))
    spec['ShoreHeather']=(.43,.82,290,[('W06_Ling0',3),('W06_Ling2',5),('W06_Ling3',2)])
    spec['YardThyme']=(.38,.68,290,[('W06_Ling0',3),('W06_Ling2',5),('W06_Ling3',2)])
    spec['GateHeather']=(.44,.72,405,[('W06_Ling0',4),('W06_Ling1',5)])
    spec['WindowHeather']=(.24,.47,221,[('W06_Ling0',3),('W06_Ling2',4),('W06_Ling3',3)])
    for i,(k,data) in enumerate(read(manifest).items()):
        lo,hi,end,types=spec[k];pts=[];q=random.Random(243+i)
        skip=set(data.get('omit',[]))
        for j,(x,y,z,yaw) in enumerate(struct.iter_unpack('<ffff',(src/(k+'.scroll')).read_bytes())):
            t=q.uniform(lo,hi);a=u.PCGPoint()
            a.transform=u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(yaw=yaw+q.uniform(-175,175)),scale=u.Vector(t,t,t))
            a.seed=492+i*37+j*6329;a.density=1.
            if j not in skip:pts.append(a)
        assert len(pts)==data['count']
        a,c=g.add_node_of_type(u.PCGCreatePointsSettings)
        setprops(c,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=pts)
        b,c=g.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
        c.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
        entries=[mesh_entry((ash if n.startswith('W05')else dest+'/')+'SM_'+n,w,end,k=='Blackthorn')for n,w in types]
        setprops(c.get_editor_property('mesh_selector_parameters'),mesh_entries=entries)
        setprops(c,seed=4237+i)
        for j,node in enumerate([a,b]):
            node.set_node_position(171+440*j,i*251)
            setprops(node,node_title=k+[' - Top of bar',' - Species'][j])
        assert g.add_edge(a,'Out',b,'In')
    g.force_notification_for_editor();assert eal.save_loaded_asset(g,False)
    print('VIOLET_UNDER_READY')
if __name__=='__main__':
    init()
    ws.dest=dest
    for row in read('relief')+read('spurs'):
        if not eal.does_asset_exist(dest+'/SM_'+row['name']):ws.bake(row,u.load_asset(ash+'M_W05_Road'))
    plants()
    plants('PCG_W06_Cliffs','foothill')


