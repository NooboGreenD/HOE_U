"""Second pass over the W05 BOR understory. Preserve western biome and collision layers."""
from pathlib import Path
import sys
from math import cos,sin,pi
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_w05_forest import Model,scaled,rgb,material,specimen,add,dest,eal,setprops
from build_w05_runtime import split,target

def bush(k):
    m=Model(k+38711)
    r=m.r
    bark=rgb(76,51,31)
    for i in range(13):
        a=i*2.39
        f=(i/13)**.55
        h=r.uniform(115,183)*(1-.55*f)
        v=r.uniform(83,137)*f
        p=(cos(a)*v,sin(a)*v,h)
        mid=(p[0]*.63,p[1]*.63,h*.38)
        m.pole((0,0,-15),mid,3.8,2.1,bark,3)
        m.pole(mid,p,2.1,.8,bark,3)
        for j in range(8):
            b=a+j*2.4
            x,y,z=p
            t=.38+.62*j/7
            a0=(x*(.58+.42*t),y*(.58+.42*t),z*t)
            size=r.uniform(19,43)
            tip=add(a0,(cos(b)*size,sin(b)*size,size*r.uniform(-.26,.78)))
            half=tuple((a+b)*.5 for a,b in zip(a0,tip))
            ab=add(half,(-sin(b)*size*.36,cos(b)*size*.36,-7))
            ba=add(half,(sin(b)*size*.36,-cos(b)*size*.36,-5))
            c=scaled(rgb(*[(114,125,55),(154,71,42)][k]),r.uniform(.56,1.52)*t)
            m.face([a0,ab,tip,ba],c,normal=(0,0,1))
            m.face([ba,tip,ab,a0],scaled(c,.77),normal=(0,0,1))
    return m

def main():
    dep={False:material(False),True:material(True)}
    for j,key in enumerate(('Bilberry','Briar')):bush(j).publish(key,dep)
    specimen(2,472,8).publish('Pinelet',dep)
    path=dest+'/PCG_West_W05Canopy'
    if eal.does_asset_exist(path):return
    graph=eal.duplicate_asset(target,path)
    assert graph and len(graph.get_editor_property('nodes'))==90
    env='/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_'
    nearby=[('Bilberry',33),('Briar',25),('Sapling',16),('Pinelet',18),('Heather',8)]
    split(graph,'Undergrowth',nearby+[(env+k,w) for k,w in (('Stump',7),('FallenLog',7),('Rock_A',5),('Rock_B',9))],3)
    split(graph,'Edge',nearby,4)
    split(graph,'Grass',[('Sedge',15),('Wildflower',2),('Greens',2)],5)
    for n in graph.get_editor_property('nodes'):
        label=str(n.get_editor_property('node_title'))
        if label not in ('W05 Edge','W05 Undergrowth'):continue
        selector=n.get_settings().get_editor_property('mesh_selector_parameters')
        entries=list(selector.get_editor_property('mesh_entries'))
        for i,entry in enumerate(entries):
            if i not in (2,3):
                d=entry.get_editor_property('descriptor')
                setprops(d,cast_shadow=False)
                setprops(entry,descriptor=d)
        setprops(selector,mesh_entries=entries)
    graph.force_notification_for_editor()
    print('W05_UNDERSTORY',len(graph.get_editor_property('nodes')),len(graph.get_all_edges()))
    assert len(graph.get_editor_property('nodes'))==105 and len(graph.get_all_edges())==123
    assert eal.save_loaded_asset(graph,False)

if __name__=='__main__':main()
