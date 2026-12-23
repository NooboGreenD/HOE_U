"""W06 only. Colliding peat shelves, gravel, fallen timber and marsh succession."""
from pathlib import Path
import sys,struct,math
from math import sin,cos,pi
sys.path.insert(0,str(Path(__file__).parent))
from violet_sites import *
import unreal as u
import build_west_watershed as ws
import build_w05_forest as wood
from build_w05_forest import Model,scaled,rgb,add,times,eal,setprops
from build_west_banks import mesh_entry
ash=wood.dest
def snag(bent):
    m=Model(228+bent);q=m.r
    bark=rgb(59,49,44)
    # A broken, partly uprooted bog pine, with bark ribs and a bleached snapped crown.
    def p(i):return (i*81-184,19*sin(i*.88),43+11*sin(i*1.41)+bent*i**2*9)
    for i in range(5):
        a,b=p(i),p(i+1)
        m.pole(a,b,39-5*i,34-5*i,bark,9)
        for j in range(6):
            t=j*pi/3
            def offset(f):return add(p(f),(0,(39-5*f)*cos(t),(39-5*f)*sin(t)))
            m.pole(offset(i),offset(i+1),3.7,2.1,scaled(bark,q.uniform(.57,2.1)),4)
        if i>0:
            s=(-1)**i
            c=add(a,(43,s*q.uniform(25,92),q.uniform(26,79)))
            d=add(c,(53,s*24,q.uniform(19,80)))
            m.pole(a,c,15,7,bark);m.pole(c,d,8,2,bark)
            m.pole(c,add(c,(-4,28*s,51)),5,1,bark,4)
        for j in range(4):
            t=q.uniform(-pi,pi)
            m.pole(add(b,(0,9*sin(t),9*cos(t))),add(b,(q.uniform(16,54),12*sin(t),15*cos(t))),5,1,rgb(121,98,68),4)
    for j in range(13):
        t=j*2.39
        c=add(p(0),(-32,69*cos(t),67*sin(t)))
        d=add(c,(-46,42*cos(t+.43),45*sin(t+.43)))
        m.pole(p(0),c,19,10,bark);m.pole(c,d,11,3,bark)
    return m
def slate(i):
    m=Model(327+i);q=m.r
    for j in range(5):
        r=(103 if j==0 else q.uniform(27,73))*(.8+.21*i)
        x,y=(0,0) if not j else (q.uniform(-114,114),q.uniform(-67,83))
        z=r*(.76 if not i else 1.21)
        t=q.random()*pi
        cols=[rgb(53,50,45),rgb(86,78,66),rgb(101,94,83),rgb(78,78,52)]
        prev=None
        for h,w,c in [(-1.9,.72,0),(.09,1,1),(.48,.88,2),(.85,.65,2),(1,.42,3)]:
            cur=[]
            for l in range(8):
                b=t+l*pi/4
                cur.append((x+w*r*cos(b)*q.uniform(.83,1.21)+h*17,y+w*r*.69*sin(b),z*(h+.16*cos(b)+q.uniform(-.082,.071))))
            if prev:
                for l in range(8):
                    m.face([prev[l-1],prev[l],cur[l],cur[l-1]],scaled(cols[c],q.uniform(.74,1.17)),(x,y,0))
            prev=cur
        m.face(cur,cols[-1],(x,y,0))
    return m
def graph():
    name='PCG_W06_TidalMargins'
    if eal.does_asset_exist(dest+'/'+name):return
    g=u.AssetToolsHelpers.get_asset_tools().create_asset(name,dest,u.PCGGraph,u.PCGGraphFactory())
    setprops(g,use_hierarchical_generation=False)
    spec={'Cobble':(.53,1.32,179,340,[('Gravel',3),('Pebbles',5)]),
          'Shale':(.43,1.42,49,690,[('Slate0',4),('Slate1',3)]),
          'Reed':(.71,1.28,179,373,[('Cattails',5),('Sedge',1)]),
          'Sedge':(.92,1.61,179,296,[('Sedge',9),('Wildflower',1)]),
          'Ling':(.85,1.43,179,323,[('Ling0',5),('Ling1',6),('Heather',2)]),
          'Fruiting':(.54,1.47,179,216,[('Buttons',1)]),
          'Snag':(.69,1.39,41,620,[('BogPine0',3),('BogPine1',1)])}
    for i,(k,data) in enumerate(json.loads((src/'riparian.json').read_text()).items()):
        lo,hi,deg,end,types=spec[k]
        pts=[]
        for j,(x,y,z,yaw) in enumerate(struct.iter_unpack('<ffff',(src/(k+'.fen')).read_bytes())):
            p=u.PCGPoint();p.transform=u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(yaw=yaw))
            p.density=1.;p.seed=55131+i*131+j*65137
            pts.append(p)
        assert len(pts)==data['count']
        a,c=g.add_node_of_type(u.PCGCreatePointsSettings)
        setprops(c,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=pts)
        b,c=g.add_node_of_type(u.PCGTransformPointsSettings)
        setprops(c,seed=52130+i,rotation_min=u.Rotator(yaw=-deg),rotation_max=u.Rotator(yaw=deg),
                 scale_min=u.Vector(lo,lo,lo),scale_max=u.Vector(hi,hi,hi),uniform_scale=True)
        s,c=g.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
        c.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
        entries=[]
        for n,w in types:
            path=dest+'/SM_W06_'+n if n.startswith(('Slate','BogPine','Ling','Buttons')) else ash+'/SM_W05_'+n
            entries.append(mesh_entry(path,w,end,k in ('Snag','Shale')))
        setprops(c.get_editor_property('mesh_selector_parameters'),mesh_entries=entries)
        setprops(c,seed=5547+i)
        seq=[a,b,s]
        for j,node in enumerate(seq):
            node.set_node_position(171+370*j,i*251)
            setprops(node,node_title=k+[' - Shore samples',' - Seasonal variation',' - Species'][j])
            if j:assert g.add_edge(seq[j-1],'Out',node,'In')
    g.force_notification_for_editor();assert eal.save_loaded_asset(g,False)
    print('VIOLET_BANK_GRAPH',len(g.get_editor_property('nodes')))
def build():
    mats={False:wood.material(False)}
    wood.dest=dest
    for i in range(2):
        snag(i).publish('BogPine'+str(i),mats,'SM_W06_')
        slate(i).publish('Slate'+str(i),mats,'SM_W06_')
    graph()
    ws.dest=dest
    m=u.load_asset(ash+'/M_W05_Road')
    assert m
    for r in json.loads((src/'banks.json').read_text()):
        if not eal.does_asset_exist(dest+'/SM_'+r['name']):ws.bake(r,m)
        print('VIOLET_BANK_MESH',r['name'])
    print('VIOLET_SHORE_READY')
if __name__=='__main__':build()
