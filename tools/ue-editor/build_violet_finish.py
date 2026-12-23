"""Final W06 overlay: flood debris and scrub, local tide wall moorings, hand-painted trade signs."""
from pathlib import Path
import sys,struct,random
sys.path.insert(0,str(Path(__file__).parent))
from violet_finishes import *
from build_violet_banks import Model,rgb,scaled,wood,mesh_entry,ws
from build_violet_guild import records,layer,read
def thorn(seed):
    m=Model(seed);q=m.r
    bark=rgb(59,51,43)
    def branch(a,t,size,w,depth):
        x,y,z=a;h=q.uniform(.42,1.52)
        end=x+cos(t)*size,y+sin(t)*size,z+h*size
        m.pole(a,end,w,.64*w,scaled(bark,q.uniform(.6,1.18)),5)
        if depth:
            for d in (-1,1):
                branch(end,t+q.uniform(.27,1.27)*d,size*q.uniform(.48,.89),w*.61,depth-1)
        elif q.random()<.54:
            for i in range(4):
                t+=2.4
                p=(end[0]+sin(t)*12,end[1]+cos(t)*12,end[2]-7)
                m.pole(end,p,4,.65,scaled(rgb(119,78,56),q.uniform(.63,1.08)),3)
    for i in range(5):branch((q.uniform(-26,26),q.uniform(-25,25),-20),i*2.39,q.uniform(29,98),q.uniform(5,11),3)
    return m
def under():
    mats={False:wood.material(False)}
    wood.dest=dest
    for i in range(2):thorn(i+81).publish('Briar'+str(i),mats,'SM_W06_')
    name='PCG_W06_TideLine'
    if eal.does_asset_exist(dest+'/'+name):return
    g=u.AssetToolsHelpers.get_asset_tools().create_asset(name,dest,u.PCGGraph,u.PCGGraphFactory())
    setprops(g,use_hierarchical_generation=False)
    spec={'Tussock':(.68,1.38,302,[('W05_Sedge',6),('W06_Ling1',2),('W05_Cattails',1),('W06_Buttons',1)]),
          'Gravel':(.43,1.19,412,[('W05_Pebbles',6),('W06_Slate0',3)]),
          'Blackthorn':(.48,1.33,435,[('W06_Briar0',2),('W06_Briar1',3),('W06_Slate1',2)])}
    for i,(k,data) in enumerate(read('under').items()):
        lo,hi,end,types=spec[k];pts=[];q=random.Random(243+i)
        for j,(x,y,z,yaw) in enumerate(struct.iter_unpack('<ffff',(src/(k+'.under')).read_bytes())):
            t=q.uniform(lo,hi);a=u.PCGPoint()
            a.transform=u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(yaw=yaw+q.uniform(-175,175)),scale=u.Vector(t,t,t))
            a.seed=492+i*37+j*6329;a.density=1.;pts.append(a)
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
def sign(k):
    m=Mesh(847+k)
    # Convex timber shield on a metal binding, built over the old clock.
    m.tube('Pitch',(0,-54,0),(0,5,0),96,96,12,'Pitch')
    m.tube('Wine' if k!=1 else 'FadedBlue',(0,5,0),(0,11,0),89,89,12)
    ring(m,'gold',(0,13,0),85,6,16,'y')
    def line(a,b,r=6):m.tube('Shell',(a[0],16,a[1]),(b[0],16,b[1]),r,r,7)
    if k==0:
        ring(m,'Shell',(0,16,50),13,5,12,'y')
        line((0,41),(0,-51));line((-32,26),(32,26))
        for s in (-1,1):
            line((0,-51),(39*s,-29));line((39*s,-29),(54*s,-4));line((54*s,-4),(37*s,-9))
    elif k==1:
        for i in [-1,1]:
            line((-34*i,-43),(34*i,43),7);line((14*i,61),(54*i,25),12)
    else:
        for s in (-1,1):
            line((-44,0),(-8,s*26));line((-8,s*26),(32,0));line((32,0),(53,s*22))
        line((53,-22),(53,22))
        m.tube('gold',(-17,11,3),(-17,26,3),6,6,10)
    return m
def fender(i):
    m=Mesh(403+i)
    for j in range(5):
        x=-440+j*95
        m.tube('SaltOak',(x,67,-497),(x,67,54-9*(j%3)),23,19,10,'Pitch')
        for z in (-202,-65,13):m.tube('iron',(x,67,z),(x,67,z+12),25,25,11)
    for j in range(3):m.box('Pitch',(-249,81,-216+76*j),(445,28,47),0,j-1)
    for x in (-372,-169):
        ring(m,'iron',(x,148,-154),63,12,16,'y')
        cable(m,(x,51,32),(x,149,-82),8,5)
    wild(m,[(365,54,-387),(437,68,-231),(382,64,-157),(286,52,-125),(264,47,-46),(199,38,-23)],24)
    if i:
        curved_pipe(m,'Verdigris',[(27,-106,20),(27,81,20),(27,81,-206),(88,82,-206),(88,142,-206)],17)
        for z in (-53,-160):ring(m,'gold',(27,81,z),21,5,14)
    else:
        for x in (11,88):
            curved_pipe(m,'iron',[(x,-64,21),(x,-64,84),(x,66,84),(x,66,-374)],7)
        for z in range(-338,79,34):beam(m,'teal',(11,66,z),(88,66,z),9)
    return m
def main():
    init()
    ws.dest=dest
    row=read('oldbank')
    if not eal.does_asset_exist(dest+'/SM_'+row['name']):ws.bake(row,u.load_asset(ash+'M_W05_Road'))
    under()
    for i in range(3):publish('Arms'+str(i),sign(i))
    for j in range(2):publish('Fender'+str(j),fender(j))
    for index,(label,(n,p,y,solid))in enumerate(read('guild')['records'].items()):
        if not n.startswith('W06_Trade') or not n.endswith('_1') or label in ('W06_Trade_0_3','W06_Trade_2_1','W06_Trade_5_7'):continue
        i=int(n[-3]);t=math.radians(y)
        d=[682,538,602,525][i]+196
        h=330*[3,2,4,3][i]+[515,651,459,556][i]*[.94,.76,1.19,.88][i]*.77
        layer('W06_Arms_'+label[-3:],'Arms'+str(index%3),(p[0]-sin(t)*d,p[1]+cos(t)*d,p[2]+h),y)
    for j,p in enumerate(read('actors')['L1_Quay']['instances']):
        angle=2+4*j
        if min(abs(angle-a) for a in [20,36,49,63,76,90,102,117,131,144,160])<6:continue
        layer('W06_Mooring%02d'%j,'Fender'+str(j%2),p,90-angle)
    (src/'finish.json').write_text(json.dumps(records))
    print('VIOLET_FINISH_READY',len(records))
if __name__=='__main__':main()
