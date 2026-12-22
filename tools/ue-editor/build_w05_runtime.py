"""Fork the West planting graph. Split only BOR visuals, with the original collision and all non-W05 planting left intact."""
from pathlib import Path
import sys
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_w05_forest import dest,eal,setprops
original='/Game/HOE/World/West/PCG_West_Nature'
target=dest+'/PCG_West_W05Grove'

def split(g,name,models,idx):
    nodes={str(n.get_editor_property('node_title')):n for n in g.get_editor_property('nodes')}
    grow=nodes[name]
    old=nodes[name+'Meshes']
    assert grow.get_settings().get_editor_property('biomes')==1
    spawn=old.get_settings()
    assert g.remove_edge(grow,'Out',old,'In')
    add,b=g.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
    b.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
    params='mesh_selector_parameters'
    entries=list(spawn.get_editor_property(params).get_editor_property('mesh_entries'))
    new=[]
    for i,(species,weight) in enumerate(models):
        entry=u.PCGMeshSelectorWeightedEntry()
        d=entries[min(i,len(entries)-1)].get_editor_property('descriptor')
        path=dest+'/SM_W05_'+species if not species.startswith('/') else species
        m=u.load_asset(path)
        assert m,path
        setprops(d,static_mesh=m)
        setprops(entry,descriptor=d,weight=weight)
        new.append(entry)
    setprops(b.get_editor_property(params),mesh_entries=new)
    setprops(b,seed=spawn.get_editor_property('seed'))
    setprops(add,node_title='W05 '+name)
    y=-2100+idx*573
    def gate(axis,value,op,x,y):
        node,c=g.add_node_of_type(u.PCGAttributeFilteringSettings)
        a=c.get_editor_property('target_attribute')
        a.import_text('PCGBegin($Position.'+axis+')PCGEnd')
        assert '$Position.'+axis in a.export_text(),a.export_text()
        t=c.get_editor_property('attribute_types')
        setprops(t,double_value=float(value))
        setprops(c,operator=getattr(u.PCGAttributeFilterOperator,op),target_attribute=a,
                 use_constant_threshold=True,attribute_types=t)
        node.set_node_position(x,y)
        return node
    # The only BOR groves outside W05 are near (12,240) in W03 and south of y=640 in W06.
    north=gate('X',-1140000,'GREATER',1230,y)
    west=gate('Y',-430000,'GREATER',1600,y+191)
    south=gate('Y',490000,'LESSER',1940,y)
    east=gate('X',-523000,'GREATER',2300,y+191)
    add.set_node_position(2680,y)
    old.set_node_position(2680,y+232)
    for a,out,c in [(grow,'Out',north),(north,'OutsideFilter',west),(west,'OutsideFilter',old),
                    (north,'InsideFilter',south),(west,'InsideFilter',south),(south,'InsideFilter',add),
                    (south,'OutsideFilter',east),(east,'InsideFilter',add),(east,'OutsideFilter',old)]:
        assert g.add_edge(a,out,c,'In')
    print('W05_SPLIT',name,len(new))

def build():
    source=u.load_asset(original)
    assert source and len(source.get_editor_property('nodes'))==75
    if eal.does_asset_exist(target):
        g=u.load_asset(target)
        assert len(g.get_editor_property('nodes'))==75
    else:g=eal.duplicate_asset(original,target)
    assert g and g!=source
    split(g,'Trees',[('Rust',40),('Honey',28),('Pine',25),('/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_LarchDead',3)],0)
    split(g,'MidForest',[('Mid0',1),('Mid1',1)],1)
    split(g,'FarForest',[('Far0',1),('Far1',1)],2)
    g.force_notification_for_editor()
    assert len(g.get_editor_property('nodes'))==90
    assert eal.save_loaded_asset(g,False)
    print('W05_GRAPH_READY',len(g.get_all_edges()))

if __name__=='__main__':build()
