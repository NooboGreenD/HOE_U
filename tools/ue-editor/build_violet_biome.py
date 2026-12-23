"""W06 lowlands. Rippled shell fungi, swathes of heath and hand-sited PCG crown groups."""
import sys,math,random
from math import sin,cos,pi
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from violet_sites import *
import unreal as u
import build_w05_forest as wood
from build_w05_forest import Model,rgb,scaled,setprops,add,diff,unit,times,eal
from build_west_banks import mesh_entry
original=wood.dest
prefix='SM_W06_'
def organ(m,pts,radii,tone,n=5,light=False):
    for j,(a,b) in enumerate(zip(pts,pts[1:])):
        if not light:m.pole(a,b,radii[j],radii[j+1],tone,n)
        else:
            d=unit(diff(b,a));h=unit(wood.cross(d,(0,1,0) if abs(d[1])<.9 else (0,0,1)))
            t=wood.cross(d,h)
            e=[add(times(h,cos(i*2*pi/n)),times(t,sin(i*2*pi/n))) for i in range(n)]
            for i in range(n):
                m.face([add(a,times(e[i-1],radii[j])),add(a,times(e[i],radii[j])),add(b,times(e[i],radii[j+1])),add(b,times(e[i-1],radii[j+1]))],tone,a,card=True)

def shell(m,center,r,az,profile,n,ratio,tilt,phase,ribs=0):
    # The upper and lower surfaces share a scalloped lip. Gills follow the shell deformations.
    def pos(t,j):
        d,z,c=profile[j]
        wave=sin(3*t+phase)+.61*sin(6*t+phase*2)+.32*sin(11*t+phase)
        a=d*(1+.068*wave+.024*sin(15*t))
        x=a*cos(t);y=a*sin(t)*ratio
        return add(center,times((x*cos(az)-y*sin(az),x*sin(az)+y*cos(az),z+x*tilt+.072*wave*d*d),r))
    def normal(t,j):
        v=diff(pos(t+.01,j),pos(t-.01,j))
        w=diff(pos(t,min(len(profile)-1,j+1)),pos(t,max(0,j-1)))
        return unit(wood.cross(v,w))
    pts=[[pos(i*2*pi/n,j)for i in range(n)]for j in range(len(profile))]
    ns=[[normal(i*2*pi/n,j)for i in range(n)]for j in range(len(profile))]
    for j in range(1,len(profile)):
        for i in range(n):
            seq=[(j-1,i-1),(j,i-1),(j,i),(j-1,i)]
            q=[pts[y][x]for y,x in seq]
            nn=[ns[y][x]for y,x in seq]
            # UE winds faces clockwise.
            t=scaled(profile[j][2],.93+.09*sin(2*pi*i/n+phase)+m.r.uniform(-.06,.06))
            m.face(q,t)
            m.parts[False][1][-4:]=nn
    m.face(pts[-1],profile[-1][2],add(center,(0,0,-r)))
    for i in range(ribs):
        t=i*2*pi/ribs
        q=[pos(t,j) for j in range(4)]
        b=[add(v,(0,0,-f*r)) for f,v in zip([.0,.068,.035,.0],q)]
        for j in (1,2,3):
            s=[q[j-1],b[j-1],b[j],q[j]]
            if j==1:s=s[1:]
            if j==3:s=s[:2]+s[3:]
            for face in [s,s[::-1]]:m.face(face,scaled(profile[j][2],.72))
def crown(seed,H,giant=False):
    m=Model(seed);q=m.r
    ochre=q.choice([rgb(137,103,71),rgb(119,88,73),rgb(151,117,77),rgb(103,87,68)])
    bark=rgb(68,59,50);frill=rgb(189,158,113);dark=rgb(48,41,39)
    stem=[(-.03,.102),(.08,.121),(.21,.089),(.36,.077),(.54,.094),(.73,.045),(.91,.028)]
    def at(f):return (H*.053*sin(f*6+seed)*f,H*.064*f*f,H*f)
    for (f,w),(g,v) in zip(stem,stem[1:]):m.pole(at(f),at(g),H*w,H*v,bark,14 if giant else 9)
    for i in range(21 if giant else 8):
        t=i*2.399+seed;reach=q.uniform(.22,.46)
        def p(f,d,a):return add(at(f),times((cos(t+a),sin(t+a),0),H*d))
        line=[p(-.036,reach,.18),p(.068,reach*.57,.04),p(.24,.097,0),p(.39,.075,.27),p(.53,.086,.51),p(.62,.061,.55)]
        rr=[H*f for f in (.011,.041,.046,.032,.029,.012)]
        organ(m,line,rr,scaled(bark,q.uniform(.57,1.64)),7 if giant else 4)
        if i%3==0:
            vein=[add(line[j],times((cos(t+.12*j),sin(t+.12*j),0),rr[j]*.93)) for j in range(1,5)]
            organ(m,vein,[.0007*H,.0023*H,.0015*H,.0004*H],frill,3,True)
    N=15 if giant else (6 if H>800 else 4)
    for i in range(N+1):
        a=i*2.399+seed*.8;f=i/N
        z=.48+f*.45+q.uniform(-.025,.023) if i<N else .947
        reach=(1-.67*f)*q.uniform(.23,.365) if i<N else 0
        r=H*(q.uniform(.18,.28)*(1-.3*f) if i<N else .254)
        def node(v,h):return add(at(h),(H*reach*v*cos(a),H*reach*v*sin(a),0))
        c=node(1,z)
        if i<N:
            line=[node(.04,z-.24),node(.34,z-.09),node(.72,z-.025),c]
            organ(m,line,[r*.23,r*.22,r*.21,r*.148],bark,7 if giant else 5)
            if giant:
                for s in [-1,1]:
                    organ(m,[add(p,(-s*r*.144*sin(a),s*r*.144*cos(a),0))for p in line],[r*.085,r*.064,r*.081,r*.024],scaled(ochre,.64),5)
        col=scaled(ochre,q.uniform(.71,1.22))
        profile=[(.07,-.19,dark),(.29,-.065,bark),(.68,.043,scaled(frill,.65)),(.975,.105,frill),
                 (1,.155,frill),(.89,.207,col),(.57,.306,scaled(col,1.17)),(.28,.337,col),(.06,.301,scaled(col,.61))]
        shell(m,c,r,a,profile,32 if giant else (14 if H>800 else 11),q.uniform(.68,1.03),q.uniform(.13,.41) if i<N else .04,seed+i,36 if giant else (8 if i==N else 0))
        if giant:
            for j in range(9):
                t=q.uniform(-1.3,1.3)+a
                b=add(c,times((cos(t),sin(t),.1),r*.57))
                organ(m,[b,add(b,(0,0,-r*q.uniform(.1,.45)))],[r*.007,.6],dark,3)
    return m
def heather(seed,field=False):
    m=Model(seed);q=m.r
    for j in range(22 if field else 10):
        a=j*2.399;spread=q.uniform(0,248 if field else 52)
        x=spread*cos(a);y=spread*sin(a)
        h=q.uniform(23,55) if not field else q.uniform(31,67)
        tip=q.uniform(7,23)
        b=q.uniform(0,6.28)
        col=q.choice([rgb(83,89,55),rgb(66,72,52),rgb(105,100,58),rgb(96,81,65)])
        bloom=q.choice([rgb(124,76,105),rgb(161,110,142),rgb(113,64,97),rgb(154,103,112)])
        for k in range(4 if field else 3):
            t=b+k*2.4
            w=(27 if field else 7)
            def p(d,z,l=0):return (x+d*cos(t)-l*sin(t),y+d*sin(t)+l*cos(t),z)
            row=[p(0,-14,-w),p(tip,h*.76,-w*.22),p(tip*1.7,h*.89),p(tip,h*.63,w*.6),p(0,-10,w)]
            for pts in [row,row[::-1]]:m.face(pts,scaled(col,q.uniform(.75,1.25)),normal=(0,0,1))
            if k==0 or (field and k==2):
                m.pole(p(0,-8),p(tip,h*.72),1.6,1,col,3)
                for f,g,s,e in [(.65,.85,.58,1),(.85,1.08,1,.09)]:
                    m.pole(p(tip*f/.72,h*f),p(tip*g/.72,h*g),s*w*.49,e*w*.49,bloom,4)
    return m
def litter():
    m=Model(574)
    for j in range(13):
        a=j*2.4;d=13+j*6;x,y=d*cos(a),d*sin(a);r=m.r.uniform(6,23)
        m.pole((x,y,-7),(x,y,r*1.26),r*.21,r*.13,rgb(158,131,92),5)
        shell(m,(x,y,r*1.3),r,a,[(.03,-.12,wood.bark),(.95,.02,rgb(198,154,95)),(1,.17,rgb(174,100,56)),(.65,.48,rgb(136,71,44)),(.12,.6,wood.bark)],8,.9,.13,a)
    return m
def colony():
    name='PCG_W06_Matriarchs'
    if eal.does_asset_exist(dest+'/'+name):return
    g=u.AssetToolsHelpers.get_asset_tools().create_asset(name,dest,u.PCGGraph,u.PCGGraphFactory())
    setprops(g,use_hierarchical_generation=False)
    for i,(site,points) in enumerate(groves.items()):
        samples=[]
        for j,(x,y,r) in enumerate(points):
            p=u.PCGPoint()
            p.transform=u.Transform(location=u.Vector(*xy(site,x,y),height(site,x,y)-35),rotation=u.Rotator(yaw=(j*137)%360),scale=u.Vector(r,r,r))
            p.density=1.;p.seed=291+i+27*j
            samples.append(p)
        root,c=g.add_node_of_type(u.PCGCreatePointsSettings)
        setprops(c,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=samples)
        spawn,b=g.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
        b.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
        setprops(b.get_editor_property('mesh_selector_parameters'),mesh_entries=[mesh_entry(dest+'/'+prefix+'Sovereign',1,2350,True)])
        for l,node in enumerate([root,spawn]):
            node.set_node_position(180+423*l,i*256);setprops(node,node_title=site+[' banks',' crown fungi'][l])
        g.add_edge(root,'Out',spawn,'In')
    g.force_notification_for_editor();assert eal.save_loaded_asset(g,False)
def build():
    if not eal.does_directory_exist(dest):eal.make_directory(dest)
    mats={False:wood.material(False),True:u.load_asset('/Game/HOE/Art/Kit/Materials/MI_Kit_VeinGlow')}
    assert all(mats.values())
    wood.dest=dest
    for name,m in [('FanHigh',crown(87,1340)),('FanLow',crown(16,835)),('Sovereign',crown(43,3925,True)),('Buttons',litter())]+[('Ling'+str(i),heather(47+i,i>=2))for i in range(4)]:
        m.publish(name,mats,prefix)
        print('VIOLET_FUNGUS',name,sum(len(p[-1]) for p in m.parts.values()))
    colony()
    path=dest+'/BM_WestRanges'
    if not eal.does_asset_exist(path):
        assert eal.duplicate_asset(original+'/BM_WestRanges',path)
    bm=u.load_asset(path)
    for k,x,y,rad in clearings:assert bm.clear_around(u.Vector2D(*xy(k,x,y)),rad*100)
    assert eal.save_loaded_asset(bm,False)
    print('VIOLET_CLEAR',len(clearings))
    target=dest+'/PCG_West_Violet'
    g=u.load_asset(target) if eal.does_asset_exist(target) else eal.duplicate_asset(original+'/PCG_West_Crowns',target)
    changed=[]
    swaps={'Heather':['Ling0','Ling1'],'HeathPatches':['Ling2','Ling3'],'Mushrooms':['FanHigh','FanLow'],'Toadstools':['Buttons']}
    for node in g.get_editor_property('nodes'):
        label=str(node.get_editor_property('node_title'));s=node.get_settings()
        if label in [*swaps,'MushroomTrunks','Meadow']:
            setprops(s,map=bm)
            if label in ['Mushrooms','MushroomTrunks']:setprops(s,step_cm=2260,fill=.64)
            changed.append(label)
        if not label.endswith('Meshes') or label[:-6] not in swaps:continue
        selector=s.get_editor_property('mesh_selector_parameters')
        entries=list(selector.get_editor_property('mesh_entries'))
        assert len(entries)==len(swaps[label[:-6]])
        for entry,name in zip(entries,swaps[label[:-6]]):
            mesh=u.load_asset(dest+'/'+prefix+name);assert mesh
            d=entry.get_editor_property('descriptor');setprops(d,static_mesh=mesh);setprops(entry,descriptor=d)
        setprops(selector,mesh_entries=entries);changed.append(label)
    print('VIOLET_BINDINGS',changed)
    assert len(changed)==10
    g.force_notification_for_editor();assert eal.save_loaded_asset(g,False)
    print('VIOLET_BIOME_READY')
if __name__=='__main__':build()
