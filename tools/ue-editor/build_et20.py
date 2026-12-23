"""Generate the full-scale Eternal Train, using the supplied 18 m / 4R sections.
Dimensions in cm. Local X forward, Z=0 track bed. Separate simple sweep geometry
from visual geometry so the moving capsule never catches on rivets or stair treads.
"""
import sys,math,json
from math import sin,cos,pi
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_et40 import art,Mesh,kit,merge,cyl,pipe,lamp,boiler,ring,turret,rail,src,eal
dest='/Game/HOE/Art/ET20'
s=src.parent/'ET40'
report={}
S=(-1,1)
L=2290
def publish(name,m,collision=False):
    key=dest+'/SM_ET20_'+name
    extent=[[round(f(p[k] for a in m.parts.values() for p in a[0]),2) for k in range(3)] for f in (min,max)]
    if not eal.does_asset_exist(key):
        dyn,slots=art.base.to_dynamic(m)
        spec=u.GeometryScriptCreateNewStaticMeshAssetOptions()
        spec.enable_recompute_normals=False
        u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,key,spec)
        asset=u.load_asset(key)
        opt=u.GeometryScriptCopyMeshToAssetOptions()
        opt.replace_materials=True
        opt.new_materials=[art.pal[k] for k in slots]
        opt.new_material_slot_names=slots
        opt.enable_recompute_normals=False
        opt.emit_transaction=False
        u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,asset,opt,u.GeometryScriptMeshWriteLOD())
        if collision:asset.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assert eal.save_loaded_asset(asset,False)
    report[name]=[extent,sum(len(p[3]) for p in m.parts.values())]
    print('ET20_PART',name,report[name])
def glass():
    path=dest+'/M_ET20_Glass'
    if eal.does_asset_exist(path):return u.load_asset(path)
    m=u.AssetToolsHelpers.get_asset_tools().create_asset('M_ET20_Glass',dest,u.Material,u.MaterialFactoryNew())
    m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('two_sided',True)
    p=u.MaterialProperty
    for cls,prop,k,v in [(u.MaterialExpressionConstant3Vector,p.MP_EMISSIVE_COLOR,'constant',u.LinearColor(.11,.18,.21,1)),(u.MaterialExpressionConstant,p.MP_OPACITY,'r',.13)]:
        e=u.MaterialEditingLibrary.create_material_expression(m,cls,-310,0)
        e.set_editor_property(k,v)
        assert u.MaterialEditingLibrary.connect_material_property(e,'',prop)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m
def stroke(m,c,a,b,r=6):m.tube(c,a,b,r,r,6)
def lampion(m,x,y,z):
    for h in (0,49):cyl(m,'gold',x,y,z+h,7,23,n=8)
    cyl(m,'light',x,y,z+6,43,17,18,8)
    for d in S:m.box('iron',(x+16*d,y,z+26),(5,5,45))
def slab(m,mat,x1,x2,y1,y2,z,h):
    m.box(mat,((x1+x2)*.5,(y1+y2)*.5,z-h*.5),(x2-x1,y2-y1,h))
def solid(m,c,mat,center,extent):
    m.box(mat,center,extent)
    c.box('iron',center,extent)
def stair(m,c,x0,x1,y,w,a,b,n):
    r=(x1-x0)/n
    h=(b-a)/n
    for i in range(n):
        xx=x0+r*i
        slab(m,'dark',xx,xx+r,y-w/2,y+w/2,a+h*(i+1),h+5)
        m.box('gold',(xx+3,y,a+h*(i+1)+.3),(6,w,2))
    angle=math.degrees(math.atan2(h,r))
    length=math.hypot(x1-x0,b-a)
    c.box('iron',((x0+x1)/2,y,(a+b)*.5-2),(length+14,w,16),0,angle)
    for d in S:
        yy=y+d*(w/2-5)
        for k in (47,103):
            stroke(m,'gold' if k>90 else 'iron',(x0,yy,a+k),(x1,yy,b+k),5)
        stroke(m,'iron',(x0,yy,a-13),(x1,yy,b-13),13)
        for i in range(0,n+1,3):cyl(m,'copper',x0+i*r,yy,a+i*h,106,5,n=6)
        c.box('iron',((x0+x1)/2,yy,(a+b)*.5+48),(length,9,90),0,angle)
        rail(m,x0,x1,yy,b)
        c.box('iron',((x0+x1)/2,yy,b+48),(x1-x0,9,99))
    m.box('copper',(x0,y,b+48),(12,w,99))
    c.box('iron',(x0,y,b+48),(12,w,99))
def well(m,c,x0,x1,y,w,z):
    for x1a,x2a,y1a,y2a in [(-L,x0,-895,895),(x0,x1,-895,y-w/2),(x0,x1,y+w/2,895),(x1,L,-895,895)]:
        for a,k in [(m,'wood'),(c,'iron')]:slab(a,k,x1a,x2a,y1a,y2a,z,23)
def archrib(m,x,y,z,r,h,d):
    for sgn in S:
        cyl(m,'copper',x+sgn*r,y,z,h,13,n=8)
        for v in (0,h-22):cyl(m,'gold',x+sgn*r,y,z+v,21,22,n=8)
    pts=[(x+r*cos(a*pi/10),y,z+h+r*.63*sin(a*pi/10)) for a in range(11)]
    pipe(m,'gold',pts,8,6)
    m.box('gold',(x,y,z+h+r*.63),(28,33,47))
def technical(m,c,role):
    from et20_apron import rolled,well_cover
    engine=role=='HL01'
    tender=role=='Tender'
    # Uninterrupted deck and continuous flanks on the tender, even at the crossing.
    c.box('iron',(0,0,96),(4580,1790,28))
    slab(m,'iron',-L,L,-388,388,110,28)
    spans=[(-L,-2155),(-825,825),(2155,L)] if engine else [(-L,-1600 if tender else -2210),(-780 if tender else -1390,1390),(2210,L)]
    for d in S:
        for a,b in spans:
            slab(m,'iron',a,b,d*565-180,d*565+180,110,28)
        if role in ('Hall','Power') and d<0:slab(m,'iron',-186,186,-895,-701,110,28)
    # No glazing below the saloon. Side access is mechanically gated.
    for d in S:
        y=885*d
        opening=0 if role in ('Hall','Power') and d<0 else None
        bays=[(-L,L)] if opening is None else [(-L,opening-181),(opening+181,L)]
        for a,b in bays:
            c.box('iron',((a+b)*.5,y,435),(b-a,22,665))
            if engine:
                m.box('iron',((a+b)*.5,y,690),(b-a,22,165))
            else:m.box('iron',((a+b)*.5,y,548),(b-a,22,439))
            for start,end in spans:
                aa,bb=max(a,start),min(b,end)
                if bb>aa:
                    rolled(m,aa,bb,d)
                    if engine:m.box('iron',((aa+bb)/2,y,469),(bb-aa,22,282))
            n=max(1,round((b-a)/336))
            dx=(b-a)/n
            for i in range(n):
                xx=a+(i+.5)*dx
                if engine and 810<abs(xx)<2190:continue
                m.box('rust' if i%4==0 else 'coal',(xx,897*d,524),(dx-14,6,323))
                m.box('copper',(xx-dx/2+6,894*d,528),(13,12,449))
                for dz in (397,650):
                    m.box('iron',(xx,d*902,dz),(dx-41,4,7))
                if i%3==1:
                    for k in range(5):m.box('iron',(xx,902*d,449+35*k),(dx*.55,5,16))
                if i%3==0:lampion(m,xx,833*d,468)
            for h in ((677,734) if engine else (318,704)):
                m.box('gold',((a+b)/2,d*897,h),(b-a,6,13))
            for z in ((627,669,719) if engine else (532,592,643)):
                stroke(m,'copper' if z!=592 else 'gold',(a,815*d,z),(b,815*d,z),14)
        if opening is not None:
            solid(m,c,'rust',(opening,y,608),(362,26,310))
            for k in S:
                m.box('gold',(opening+k*184,y,276),(10,28,345))
                lampion(m,opening+k*217,843*d,346)
        for x in (-1190,-553,122,788,1420):
            if d==1 and x<0:continue
            if engine and abs(x)>810:continue
            if d==-1 and opening==0 and abs(x)<230:continue
            cyl(m,'iron',x,753*d,110,620,26,n=10)
            for z in (151,663):cyl(m,'gold',x,753*d,z,14,33,n=10)
        # Wheel wells in the outboard service galleries.
        if engine:
            from hl01_drive import guards
            guards(m,c,d)
            continue
        for x in ([-1190,1800] if tender else [-1800,1800]):
            h=157
            w=820 if engine else 800
            c.box('iron',(x,600*d,110+h/2),(w,414,h))
            m.box('coal',(x,391*d,110+h/2),(w,12,h))
            for k in S:
                m.box('iron',(x+k*(w/2-9),600*d,110+h/2),(18,430,h))
                m.box('copper',(x+k*(w/2-9),820*d,187),(18,15,211))
            m.box('iron',(x,600*d,103+h),(w,435,14))
            well_cover(m,x,d,engine)
            for j in range(9):m.tube('gold',(x-348+j*87,d*888,318),(x-348+j*87,d*900,318),7,7,6)
            m.box('rust',(x,601*d,116+h),(890 if engine else 760,405,12))
            for i in (-1,0,1):
                m.box('copper',(x+295*i,600*d,119+h),(18,410,12))
    for end in S:
        closed=(role=='Tail' and end<0) or (engine and end>0)
        for d in S:
            solid(m,c,'iron',(end*2276,d*525,432),(28,740,678))
            m.box('gold',(end*2257,d*164,313),(18,21,411))
            lampion(m,end*2223,d*220,420)
        if closed:solid(m,c,'iron',(end*2276,0,432),(28,310,678))
        else:solid(m,c,'iron',(end*2276,0,597),(28,310,340))
    for y in (-298,-18,685):
        stroke(m,'copper',(-2250,y,704),(2250,y,704),16)
    for x in range(-2060,2200,468):
        for d in S:m.box('iron',(x,131*d,111.3),(20,13,2.4))
        m.box('iron',(x,0,110.5),(9,735,1))
        m.box('dark',(x,-323,742),(23,1060,36))
        lampion(m,x,-131,659)
    for y in (-142,142):m.box('gold',(0,y,111),(4548,7,2))
    well(m,c,-1430,-150,297,224,790)
    stair(m,c,-1430,-150,297,224,110,790,34)
    # Boiler banks and local control panels leave an unobstructed central service walk.
    if engine or tender:
        for x in (-810,850):
            for d in S:
                if d>0 and x<0:continue
                if engine and d>0:x=448
                if d<0 and engine:continue
                solid(m,c,'dark',(x,d*588,150),(588,421,80))
                turret(m,x,d*587,190,170,499,False)
                for k in range(4):cyl(m,'gold',x,d*587,240+k*95,11,178)
        if engine:
            solid(m,c,'iron',(0,-515,130),(2300,638,40))
            c.box('iron',(0,-520,384),(2240,672,520))
            for x in (-850,-210,420,939):
                cyl(m,'copper',x,-624,254,336,115)
                for h in (265,465,557):cyl(m,'gold',x,-624,h,16,128)
                cyl(m,'iron',x,-624,585,65,112,38)
                stroke(m,'copper',(x,-624,620),(x,-624,709),26)
                m.tube('gold',(x,-524,473),(x,-473,473),44,41,20)
                m.tube('cream',(x,-473,473),(x,-470,473),37,37,20)
                stroke(m,'iron',(x,-466,473),(x-11,-466,495),3)
            pipe(m,'gold',[(-1125,-720,294),(-1125,-720,700),(1123,-720,700),(1123,-720,294)],24)
            for x in (-994,830):
                ring(m,'rust',(x,-221,325),63,7,16,'y')
                for i in range(6):stroke(m,'gold',(x,-224,325),(x+60*cos(i*pi/3),-224,325+60*sin(i*pi/3)),4)
            rail(m,-1210,1203,-184,114)

def upper(m,c,role):
    from et20_roles import works,care,sleep,trade,civil,paint
    finish=paint(role)
    for d in S:
        # Broad windows with transparent panes, a solid sill and an invisible safety stop.
        c.box('iron',(0,885*d,1260),(4566,18,958))
        for z,h,w,k in [(793,65,1800,'copper'),(849,79,1774,finish),(1269,87,1798,'iron'),(1329,46,1791,'gold'),(1679,122,1798,finish),(1741,18,1799,'gold')]:
            m.box(k,(0,(w/2-24)*d,z),(4574,48,h))
        for z,h in [(1059,344),(1485,265)]:
            m.box('glass',(0,d*868,z),(4518,2,h))
            m.box('copper',(0,d*864,z+55),(4524,9,10))
        for j in range(13):
            x=-2220+370*j
            m.box('iron',(x,852*d,1250),(53,76,955))
            m.box('copper',(x,d*894,1252),(20,11,931))
            for z in (880,1226,1370,1629):
                m.box('gold',(x,d*852,z),(76,87,15))
            if j<12 and (role in works or role in sleep or role in care) and (j%2==0 if role not in ('Tender','Freight','Forge') else j%3!=1):
                for h,hh in [(1051,335),(1480,267)]:
                    m.box(finish,(x+185,d*876,h),(345,25,hh))
                    for dz in (-90,91):m.box('iron',(x+185,d*895,h+dz),(301,7,8))
                    if role in works:
                        for k in range(5):m.box('coal',(x+185,d*895,h-60+30*k),(181,9,13))
                    elif role in care and h<1300:
                        for w,l in [(156,44),(44,156)]:m.box('teal',(x+185,d*898,h),(w,8,l))
                    else:
                        for k in (-112,112):m.box('gold',(x+185+k,d*897,h),(10,9,161))
            elif j<12:
                for k in (1,2):m.box('iron',(x+123*k,871*d,1250),(10,12,863))
                for k in S:
                    m.box('copper',(x+185+118*k,855*d,1161),(171,23,17),0,-k*42)
            if j%3==0:lampion(m,x,d*779,1410)
        # Upper balcony with a stair on the port side. Both ends cross the nave.
        sections=[(-2255,2255,405,861)] if d>0 else [(-2255,200,-861,-405),(200,1200,-861,-675),(1200,2255,-861,-405)]
        for x0,x1,y0,y1 in sections:
            slab(m,'wood',x0,x1,y0,y1,1300,28)
            slab(c,'iron',x0,x1,y0,y1,1300,28)
        rail(m,-1770,1770,d*406,1300)
        c.box('iron',(0,d*408,1352),(3536,12,107))
        m.box('gold',(0,d*402,1275),(3580,9,15))
        for j in range(8):
            x=-1561+j*446
            if d>0 and -1800<x<97:continue
            if d<0 and 0<x<1340:continue
            if role in trade+civil+('Sleeper','Dining'):archrib(m,x,474*d,792,211,313,d)
        for z in (915,1530):m.box('gold',(0,d*889,z),(4565,8,7))
        for x in (-1980,1980):
            if d==1:continue
            slab(m,'wood',x-214,x+214,-405,405,1300,28)
            slab(c,'iron',x-214,x+214,-405,405,1300,28)
            solid(m,c,'copper',(x*.894,0,1350),(13,817,100))
    stair(m,c,200,1200,-540,270,790,1300,27)
    # End windows, bridge deck and pilasters.
    for d in S:
        c.box('iron',(2264*d,0,1270),(27,1740,980))
        m.box('iron',(2264*d,0,851),(38,1750,116))
        m.box('glass',(2264*d,0,1273),(2,1730,770))
        for y in range(-840,841,210):
            m.box('copper',(2267*d,y,1280),(32,16,811))
        for h in (1210,1330,1661):m.box('iron',(2264*d,0,h),(46,1787,40))
        m.box(finish,(2262*d,0,1745),(43,1780,136))
        m.box('glass',(2262*d,0,1860),(4,1270,215))
    # Curved lantern roof, clerestory, hanging fixtures.
    def roof(i):
        a=pi*i/14
        rise=106 if role in works else 158 if role in care else 216 if role in sleep else 345
        return 891*cos(a),1740+rise*(min(1,sin(a)*1.6) if role in works+care else sin(a))
    for i in range(14):
        y,z=roof(i)
        p,q=roof(i+1)
        skylight=role in ('Hall','Commons') and i<5
        for x0,x1 in ([(-2274,1192),(1668,2274)] if skylight else [(-2274,2274)]):
            a=(x0,y,z);b=(x0,p,q);f=(x1,p,q);g=(x1,y,z)
            mat='glass' if i in ((3,4,5,8,9,10) if role in trade+civil else (5,8) if role in sleep+care else (6,7)) else finish
            m.face(mat,[a,b,f,g],(0,0,900))
            if mat!='glass':m.face('iron',[(x,v,h-6) for x,v,h in (a,b,f,g)],(0,0,2900))
            stroke(m,'copper',a,g,10)
    for j in range(11):
        x=-2240+j*448
        if role in ('Hall','Commons') and 1190<x<1671:continue
        pipe(m,'iron',[(x,*roof(i)) for i in range(15)],21,6)
        pipe(m,'gold',[(x,roof(i)[0],roof(i)[1]-22) for i in range(15)],6,5)
        if j in (2,5,8) and role not in works+care:
            cyl(m,'iron',x,0,1610,453,9)
            ring(m,'gold',(x,0,1636),117,7,16)
            for i in range(6):
                a=i*pi/3
                lampion(m,x+116*cos(a),116*sin(a),1600)
                stroke(m,'copper',(x,0,1750),(x+116*cos(a),116*sin(a),1636),5)
    # Independently accessible sections share a central skylight and a clear aisle.
    if role in ('Hall','Market','Rows'):
        for x in ([-1941] if role=='Hall' else [-1941,1941]):
            turret(m,x,0,2040,157,293 if role=='Hall' else 222)
def table(m,c,x,y,w=246,h=115,z=790):
    c.box('iron',(x,y,z+44),(w,h,88))
    m.box('wood',(x,y,z+85),(w,h,10))
    for sgn in S:
        for d in S:cyl(m,'copper',x+sgn*(w/2-13),y+d*(h/2-11),z,83,9,n=7)
    m.box('gold',(x,y,z+73),(w-5,h-5,6))
    lampion(m,x-w*.31,y,z+90)
def seat(m,c,x,y):
    solid(m,c,'dark',(x,y,817),(103,93,54))
    m.box('cloth',(x,y,849),(103,90,13))
    solid(m,c,'wood',(x-49,y,891),(14,99,113))
def console(m,c,x,y):
    solid(m,c,'wood',(x,y,837),(77,176,94))
    m.box('copper',(x,y,900),(92,185,20),0,17)
    for k in range(3):
        yy=y+(k-1)*53
        m.tube('gold',(x-14,yy,917),(x-25,yy,937),18,17,14)
        m.tube('cream',(x-25,yy,937),(x-28,yy,942),14,14,14)
        stroke(m,'iron',(x-29,yy,943),(x-33,yy-6+k*7,951),1.6)
        stroke(m,'copper',(x-28,yy,891),(x-45,yy,921),3)
def fit(m,c,role):
    if role=='Hall':
        # Functional route board is attached to the front of this alcove in C++.
        solid(m,c,'dark',(612,-311,962),(464,30,344))
        for x in (415,809):cyl(m,'gold',x,-278,790,346,15)
        m.box('gold',(612,-278,1134),(443,32,28))
        lampion(m,803,-251,993)
        for d in S:
            table(m,c,1526,d*589,313,125)
            for x in (-1830,-1480,-1090):console(m,c,x,d*672)
        cyl(m,'wood',-601,-102,790,112,185)
        c.box('iron',(-601,-102,846),(325,320,112))
        for z,r in ((899,205),(1030,129),(1160,76),(1277,46)):
            ring(m,'gold',(-601,-102,z),r,7,22)
        cyl(m,'copper',-601,-102,893,450,18)
        for j in range(8):
            a=pi*j/4
            lampion(m,-601+168*cos(a),-102+168*sin(a),905)
    elif role in ('Market','Rows','Court'):
        for d in S:
            for j in range(6):
                x=-1900+j*734
                if x>0 and d<0 and x<1320 or x<0 and d>0 and x>-1580:continue
                y=d*547
                table(m,c,x,y,443,152)
                for k in S:cyl(m,'gold',x+k*212,y,790,363,8,n=7)
                for i in range(10):
                    m.box(('cloth' if role!='Rows' else 'spruce') if i%2 else 'cream',(x-211+i*47,y,1140),(46,318,13),90,d*13)
                for i in range(8):
                    xx=x-117+39*i
                    cyl(m,('copper','teal','rust','gold')[i%4],xx,y,881,40+i%3*13,14,10,7)
                    cyl(m,'gold',xx,y,921+i%3*13,13,7,n=7)
    else:
        for x in (-1722,-887,762,1668):
            for d in S:
                if x in (-887,762):continue
                solid(m,c,'wood',(x,d*622,821),(361,211,62))
                m.box('cream',(x,d*622,868),(347,201,32))
                m.box('teal' if role=='Clinic' else 'cloth',(x+38,d*622,893),(250,204,18))
                solid(m,c,'dark',(x-218,d*625,995),(16,401,410))
        table(m,c,445,668,340,132)
        seat(m,c,143,653)
    if role in ('Market','Rows'):return
    for d in S:
        for x in (-1498,-654,455,1330):
            if x>0 and d<0 and x<1300:continue
            if role=='Hall' and x>1200 and d>0:continue
            solid(m,c,'wood',(x,d*755,1327),(236,84,54))
            m.box('cloth',(x,d*754,1360),(231,80,13))
            m.box('gold',(x,d*793,1398),(231,7,12))
def body(role):
    m,c=Mesh(4051),Mesh(4112)
    technical(m,c,role)
    if role=='HL01':
        from hl01_engine import traction
        traction(m,c)
    else:
        upper(m,c,role)
        fit(m,c,role)
    return m,c
def gear(name):
    m=Mesh(666)
    if name in ('Driver','Axle'):
        r=154 if name=='Driver' else 96
        m.tube('iron',(0,-762,0),(0,762,0),26,26,10)
        for d in S:
            for a in (480,720):
                kit.wheel(m,0,d*(a-23),d*(a+26),0,r,12)
                m.tube('iron',(0,d*(a-22),0),(0,d*(a-15),0),r+7,r+7,20)
                for j in range(10):
                    t=j*pi/5
                    stroke(m,'gold',(0,d*(a+23),0),(r*.85*cos(t),d*(a+23),r*.85*sin(t)),5)
            m.tube('copper',(0,746*d,0),(0,786*d,0),41,26,12)
            if name=='Driver':
                ring(m,'copper',(0,d*748,0),139,8,36,'y')
                m.tube('iron',(78,d*743,0),(78,d*809,0),23,22,12)
                m.tube('gold',(78,d*805,0),(78,d*839,0),15,14,12)
    if name=='Fly':
        for y in (-32,32):ring(m,'gold',(0,y,0),212,14,32,'y')
        ring(m,'iron',(0,0,0),208,26,32,'y')
        m.tube('copper',(0,-134,0),(0,80,0),46,46,16)
        for i in range(10):
            t=i*pi/5
            m.tube('copper',(0,0,0),(205*cos(t),0,205*sin(t)),19,11,8)
        m.tube('gold',(81,22,0),(81,61,0),20,20,10)
    if name=='Rod':
        m.tube('copper',(0,0,0),(100,0,0),14,9,10)
        for x in (0,100):m.tube('gold',(x,-17,0),(x,17,0),18,18,14)
    if name=='Shutter':
        m.box('iron',(0,0,0),(366,26,352))
        for d in S:
            for i in range(6):
                m.box('rust',(-150+60*i,d*14,0),(54,6,290))
            for z in (-152,0,152):m.box('gold',(0,18*d,z),(364,7,17))
            for x in (-131,-37,37,131):m.box('iron',(x,21*d,0),(7,8,338))
            ring(m,'gold',(0,d*22,0),42,6,12,'y')
    if name=='Gangway':
        m.box('dark',(0,0,-12),(100,302,24))
        for d in S:
            m.box('iron',(0,150*d,150),(100,14,332))
            m.box('gold',(0,138*d,102),(100,8,8))
            for i in range(16):m.box('copper',(-47+i*6.25,143*d,143),(2,9,308))
        m.box('iron',(0,0,321),(100,309,20))
        for i in range(16):m.box('iron',(-47+i*6.25,0,1.3),(1.3,272,2))
    if name=='Gauge':
        for a,b,h,k in [(-912,-800,-20,4),(-800,800,4,4),(800,912,4,-20)]:
            m.face('stone',[(-67,a,h),(67,a,h),(67,b,k),(-67,b,k)],(0,0,-300))
        m.box('iron',(0,0,-15),(128,1600,25))
        for x in (-30,30):m.box('dark',(x,0,5),(33,1600,7))
        for y in (-720,-480,480,720):
            for z,w,h,k in [(8,34,4,'iron'),(11,10,6,'iron'),(14,18,4,'Steel')]:
                m.box(k,(0,y,z),(133,w,h))
            for x in (-30,30):
                m.box('iron',(x,y,9),(31,58,4))
                for d in S:m.box('copper',(x,y+d*21,12),(9,9,5))
        for d in S:
            m.box('iron',(0,d*767,8),(131,23,10))
            m.box('coal',(0,d*858,-3),(132,30,7))
    return m
def main():
    if not eal.does_directory_exist(dest):eal.make_directory(dest)
    art.pal.update(coal=art.pal['obsidian'],Steel=u.load_asset('/Game/HOE/Art/Environment/Ashwood/Materials/MI_Dress_RailSteel'),BlackMetal=art.pal['iron'],Brass=art.pal['gold'],glass=glass())
    art.pal.update({k:u.load_asset(art.dest+'/M_W05_'+v) for k,v in dict(fir='Fir',oak='Oak',wood='Bark',grey='Silverwood',dark='Tar').items()})
    assert all(art.pal.values())
    for name in ['Driver','Axle','Fly','Rod','Shutter','Gangway','Gauge']:publish(name,gear(name),name in ('Gangway','Shutter'))
    for role in ['HL01','Hall','Tender','Market','Rows','Clinic','Habitat','Tail','Court']:
        m,c=body(role)
        publish(role,m)
        publish(role+'_Walk',c,True)
    from build_w05_travel import crossing
    publish('Crossing',crossing(),True)
    (s/'et20.json').write_text(json.dumps(report,indent=2))
    print('ET20_BUILT',len(report))
if __name__=='__main__':main()
