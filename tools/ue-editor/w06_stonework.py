from w06_clear_roads import *
from build_w05_yards import bp
from violet_core import cable
def causeway():
    m=Mesh(5517)
    # Local +X is seaward. Meet the 170 m sea wall at the shared paving datum.
    for i in range(99):
        x=-2060+39*(i+.5)
        def z(x):return 62-51*max(0,min(1,(x+2020)/463))
        angle=degrees(atan2(z(x+19)-z(x-19),38))
        w=378+max(0,-x-1557)*.22
        mat=m.rng.choice(['PortShipwood','PortUmber','SaltOak','PortShipwood'])
        m.box(mat,(x,0,z(x)-8),(38.4,w,16),0,angle)
        # Back the open joints between planks with continuous, inset oak decking.
        m.box('PortTarOak',(x,0,z(x)-10),(39.45,w-9,15),0,angle)
        for s in [-1,1]:
            m.tube('iron',(x,148*s,z(x)-3),(x,148*s,z(x)+1.2),2.6,2.4,6)
    for s in (-1,1):
        for a,b in [(-2060,-2020),(-2020,-1557),(-1557,1788)]:
            beam(m,'PortTarOak',(a,s*147,z(a)-28),(b,s*147,z(b)-28),33,39)
        for j in range(11):
            x=-1890+360*j
            top=z(x)+(101 if j<=1 else 41 if j%2 else 16)
            m.tube('PortTarOak',(x,s*179,-1060),(x,s*179,top),19,15,12,'PortDun')
            for h in [top-11,z(x)-71]:ring(m,'iron',(x,s*179,h),16,2.6)
            if j==0:
                for d in [0,-38]:beam(m,'PortShipwood',(x,s*179,top+d),(x+360,s*179,z(x+360)+101+d),11)
            if j==1:art.lantern(m,x,s*179,top)
        for j in [3,6,9]:
            x=-1890+360*j
            ring(m,'PortDun',(x,s*139,17),30,4)
            ring(m,'PortDun',(x,s*139,21),25,3)
            ring(m,'PortTarOak',(x,s*196,-102),43,9,16,'y')
    return m

def chapel():
    # Preserve the authored nave, doors and steps. The new skin belongs only to L1.
    b=bp.load({'Chapel':'arch-chapel'})['Chapel']
    m=bm.shell(b)
    colors=dict(Stone='PortDampStone',Ashlar='PortCobble',Timber='PortTarOak',FreshWood='PortShipwood',
      Brass='copper',Patina='PortGreenCopper',BlackMetal='PortGalena',White='PortLimewash',PaintCream='PortDun',
      Cream='PortLimewash',Lime='PortLimewash',GreyWood='Shale',Brick='HarbourBrick',Glass='Woad',Glow='PortGlow1',
      Iron='iron',Steel='iron',Tar='Pitch',Wattle='PortDun',Needles='PortGalena')
    for k in list(m.parts):
        if k not in art.pal:bm.pour(m,k,colors.get(k,'PortUmber'))
    # Slate courses on the narthex and chancel.
    for x,l,w in [(900,2400,600),(-1000,1200,400)]:
        cover=Mesh(l)
        courses(cover,l,w,536,w/2,62,'PortGalena',26)
        merge(m,cover,(x,0,0),90)
    # Standing-seam copper dome, lantern and finial retaining the Synod seal.
    for i in range(20):
        t=i*pi/10
        def dome(j):
            a=pi*j/12;r=cos(a)
            return (-100+634*r*cos(t),1036*r*sin(t),710+475*sin(a))
        for j in range(6):m.tube('PortGreenCopper' if i%5 else 'copper',dome(j),dome(j+1),8,7,9)
        if i%2==0:
            x,y,z=dome(0)
            m.tube('PortCobble',(x,y,556),(x,y,z),13,10,9,'PortDun')
    for z,r in [(1142,130),(1171,108),(1324,105),(1344,109),(1478,70)]:
        ring(m,'PortGreenCopper',(-100,0,z),r,10,24)
    for j in range(8):
        a=j*pi/4
        beam(m,'PortTarOak',(-100+94*cos(a),94*sin(a),1174),(-100+87*cos(a),87*sin(a),1328),13)
    # Stepped stone buttresses follow the room boundaries. Keep the centre entrance clear.
    for s in [-1,1]:
        for x in [-737,-355,10,387,674,1159]:
            for j in range(7):
                w=105-6*j
                m.box('PortDampStone' if j<2 else 'PortCobble',(x,s*(1200+w/2),-25+79*j),(74,w,77))
                if j in [1,5]:m.box('PortDun',(x,s*(1200+w/2),14+79*j),(87,w+9,9))
        for y in (335,762,1152):
            for j in range(8):
                m.box('PortDampStone' if j<2 else 'PortCobble',(1235,s*y,24+62*j),(77,64,61))
            m.box('PortDun',(1235,s*y,504),(103,93,26))
        for z in [87,114,468,513]:
            m.box('PortDun' if z in (114,513) else 'PortTarOak',(1223,725*s,z),(24,943,15))
        for y in [200,600,1000]:
            for j in range(10):
                def arch(r,a):return (1232,s*y+r*cos(a),246+r*sin(a))
                beam(m,'PortCobble',arch(61,j*pi/10),arch(61,(j+1)*pi/10),17,20)
            for t in [-1,1]:m.box('PortCobble',(1231,s*y+61*t,185),(20,17,122))
        for j in range(10):
            m.box('PortCobble',(1257,s*156,10+36*j),(90,53,35))
        art.lantern(m,1310,s*162,247)
    for j in range(20):
        def crown(i):return (1255,156*cos(pi*i/20),351+156*sin(pi*i/20))
        beam(m,'PortDun' if j not in (9,10) else 'copper',crown(j),crown(j+1),43,58)
    return m

def install_blocks():
    palette();palette2()
    before=dirty()
    labels=['L1_Pier_%02d'%j for j in range(1,5)]
    church='L1_Chapel_01'
    cur=current({church,*labels,'L1_Quay','L1_Mole'})
    check(cur,{church,*labels,'L1_Quay'},before)
    pending=[]
    publish('QuayTongueOak',causeway())
    yield
    for k in labels:
        a=cur[k]
        assert a.static_mesh_component.static_mesh.get_name() in ('SM_West_Pier','SM_W06_QuayTongue','SM_W06_QuayTongueOak')
        swap(a,'QuayTongueOak',pending)
    # The old instanced quay and the new stone cap overlapped in the same plane.
    # Retain the former as submerged masonry under the cap, leaving the mole intact.
    q=cur['L1_Quay']
    if abs(pos(q)[2])<.1:
        assert sum(c.get_instance_count() for c in q.get_components_by_class(u.InstancedStaticMeshComponent))==45
        move(q,[0,0,-103],None)
        pending.append(q)
    commit(pending,before)
    print('ROAD_PIER',len(pending),dirty()-before)
    yield
    pending=[]
    publish('SynodTide',chapel())
    assert cur[church].static_mesh_component.static_mesh.get_name() in ('SM_W05_Chapel','SM_W06_SynodTide')
    swap(cur[church],'SynodTide',pending)
    commit(pending,before)
    print('ROAD_CHURCH',len(pending),dirty()-before)
    yield
