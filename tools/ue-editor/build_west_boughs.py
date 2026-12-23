"""Regional close trees. Reuse the surveyed trunk footprints and weighted PCG seeds."""
from pathlib import Path
import math,sys,random
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_w05_forest import Model,bough,bark,material,scaled,rgb,add,diff,unit,times,cos,sin,pi,dest,eal,setprops
prefix='SM_West_Range_'
def oak(seed,h,radius,index):
    # Match the first two trunk sections to the original invisible solid, including its lean.
    r=h*.036
    m=Model(seed)
    q=m.r
    x,y=[q.uniform(-.04,.04)*h for _ in range(2)]
    fork=(x,y,.26*h)
    base=(x*.4,y*.4,h*.05)
    m.pole((0,0,-85),base,r*1.7,r*1.15,bark,11)
    m.pole((x*.4,y*.4,h*.04),fork,r*1.15,r*.92,bark,11)
    for i in range(9):
        a=i*2.399
        m.pole(add(base,(0,0,r*.57)),(cos(a)*r*3.1,sin(a)*r*3.1,-r*.65),r*.59,r*.14,bark,6)
    green=[rgb(100,127,66),rgb(141,145,69),rgb(77,111,63)][index]
    def cluster(p,a,span,high):
        # Split the crown into large boughs and tilted, drooping sprays.
        for j in range(6):
            b=a+j*2.39996+q.uniform(-.29,.29)
            length=span*q.uniform(.64,1.08)
            tilt=q.uniform(-.47,.56)+high
            col=scaled(green,q.uniform(.74,1.25)*(.64+.61*p[2]/h))
            bough(m,p,b,length,tilt,col)
    for j in range(11):
        a=j*2.39996+q.uniform(-.3,.3)
        f=j/10.
        l=radius*(.6-.41*f**1.8)*q.uniform(.72,1.07)
        z=h*(.49+.32*f+q.uniform(-.055,.052))
        def point(u,v,w):return (x+l*(cos(a)*u-sin(a)*v),y+l*(sin(a)*u+cos(a)*v),fork[2]+(z-fork[2])*w)
        start=add(fork,(0,0,-r*.35))
        bend=point(.32,q.uniform(-.24,.24),.32)
        elbow=point(.72,q.uniform(-.16,.16),.58)
        tip=point(1,0,1)
        m.pole(start,bend,.58*r,.38*r,bark,6)
        m.pole(bend,elbow,.4*r,.26*r,bark,5)
        m.pole(elbow,tip,.27*r,.12*r,bark,5)
        side=point(.81,q.choice([.43,-.43]),.89)
        m.pole(elbow,side,.22*r,.064*r,bark,4)
        cluster(tip,a,radius*q.uniform(.36,.54),.13+f*.23)
        cluster(side,a+1.3,radius*q.uniform(.31,.47),.02)
        if j%2==0:
            spur=add(bend,(cos(a+.98)*184,sin(a+.98)*184,72))
            m.pole(bend,spur,r*.17,3,bark,4)
    for j in range(6):
        a=j*1.047
        bough(m,(x,y,h*.765),a,radius*.365,.62,scaled(green,1.2))
    return m
def spruce(seed,h,r,tiers,low,spread):
    m=Model(seed)
    q=m.r
    green=rgb(57,91,78) if seed%2 else rgb(64,92,69)
    for i in range(5):
        a,b=i/5,(i+1)/5
        m.pole((0,0,h*a-76 if not i else h*a),(0,0,h*b),r*(1-a*.965),r*(1-b*.965),bark,8)
    for i in range(6):
        a=i*1.047
        m.pole((0,0,r*2.1),(cos(a)*r*3.2,sin(a)*r*3.2,-17),r*.54,r*.14,bark,5)
    for i in range(tiers+2):
        f=i/(tiers+2)
        for j in range(7):
            a=j*.8976+i*2.39996+q.uniform(-.31,.31)
            p=(0,0,h*(low+(.978-low)*f+q.uniform(-.012,.012)))
            l=h*spread*(1.07-.89*f)*q.uniform(.67,1.18)
            drop=-.29+f*.61+q.uniform(-.16,.16)
            end=(l*cos(a)*.74,l*sin(a)*.74,p[2]+l*(drop*.66-.059))
            if j%2==0:m.pole(p,end,r*.23*(1-f)+1,1.2,bark,3)
            bough(m,p,a,l,drop,scaled(green,q.uniform(.66,1.29)*(.71+.49*f)))
    for i in range(5):bough(m,(0,0,.93*h),i*1.257,h*.04,1.93,green)
    return m
def build():
    wood=material(False)
    leaves=material(True,'West_Oak')
    needles=material(True)
    for i,(h,w) in enumerate([(1700,900),(1350,820),(1950,980)]):
        oak(201+i,h,w,i).publish('Oak_'+'ABC'[i],{False:wood,True:leaves},prefix)
    for i,args in enumerate([(2600,34,13,.1,.17),(3200,42,15,.16,.155),(1500,20,10,.06,.2)]):
        spruce(232+i,*args).publish('Spruce_'+'ABC'[i],{False:wood,True:needles},prefix)
    target=dest+'/PCG_West_Crowns'
    if eal.does_asset_exist(target):return
    g=eal.duplicate_asset(dest+'/PCG_West_Ranges',target)
    changed=0
    for node in g.get_editor_property('nodes'):
        label=str(node.get_editor_property('node_title'))
        if label not in ('OaksMeshes','SprucesMeshes'):continue
        selector=node.get_settings().get_editor_property('mesh_selector_parameters')
        entries=list(selector.get_editor_property('mesh_entries'))
        assert len(entries)==3
        for i,entry in enumerate(entries):
            model=('Oak_' if label=='OaksMeshes' else 'Spruce_')+'ABC'[i]
            d=entry.get_editor_property('descriptor')
            tree=u.load_asset(dest+'/'+prefix+model)
            assert tree
            setprops(d,static_mesh=tree)
            setprops(entry,descriptor=d)
            changed+=1
        setprops(selector,mesh_entries=entries)
    assert changed==6
    g.force_notification_for_editor()
    assert eal.save_loaded_asset(g,False)
    print('WEST_CANOPY_READY',changed)
if __name__=='__main__':build()
