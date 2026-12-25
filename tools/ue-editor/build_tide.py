"""Separate W06-only finish, no change to the continental sea plane."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from build_w06_approach import *
from violet_finishes import base,ash,coat
from place_violet_detail import apply_meshes,current,dirty,actors,spawn,commit
def ripple():
    base.MAT_DIR=dest
    m=base._new_material('M_W06_Swell')
    m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    e,op=base._expr,base._op
    link=u.MaterialEditingLibrary.connect_material_property
    prop=u.MaterialProperty
    mul,lerp=u.MaterialExpressionMultiply,u.MaterialExpressionLinearInterpolate
    uv=e(m,u.MaterialExpressionTextureCoordinate,-2010,50)
    def layer(y,scale,a,b):
        at=op(m,mul,-1760,y,uv,None,const_b=scale)
        pan=e(m,u.MaterialExpressionPanner,-1510,y,speed_x=a,speed_y=b)
        base._link(at,pan,'Coordinate')
        t=u.load_asset(ash+'T_W05_Scree')
        s=e(m,u.MaterialExpressionTextureSample,-1250,y,texture=t,sampler_type=base._sampler(t))
        base._link(pan,s,'UVs')
        return s
    def rgb(x,y,col):return e(m,u.MaterialExpressionConstant3Vector,x,y,constant=u.LinearColor(*col,1))
    waves=op(m,lerp,-950,0,layer(-230,32,.027,.014),layer(120,63,-.034,.022),None,const_alpha=.49)
    def mask(node,r,g,b,y):
        c=e(m,u.MaterialExpressionComponentMask,-776,y,r=r,g=g,b=b,a=False)
        base._link(node,c,'');return c
    rg=mask(waves,False,True,True,-277)
    normal=op(m,mul,-542,-277,op(m,u.MaterialExpressionSubtract,-666,-355,rg,None,const_b=.5),None,const_b=1.56)
    xyz=op(m,u.MaterialExpressionAppendVector,-350,-205,normal,e(m,u.MaterialExpressionConstant,-545,-57,r=1.))
    norm=e(m,u.MaterialExpressionNormalize,-200,-162)
    base._link(xyz,norm,'');assert link(norm,'',prop.MP_NORMAL)
    tint=op(m,lerp,-351,247,rgb(-592,202,(.009,.037,.048)),rgb(-592,366,(.088,.185,.165)),mask(waves,True,False,False,115))
    assert link(tint,'',prop.MP_BASE_COLOR)
    assert link(e(m,u.MaterialExpressionConstant,-192,420,r=.22),'',prop.MP_ROUGHNESS)
    dist=op(m,u.MaterialExpressionDistance,-1380,750,uv,e(m,u.MaterialExpressionConstant2Vector,-1650,820,r=.5,g=.5))
    fade=op(m,u.MaterialExpressionSubtract,-1100,750,None,dist,const_a=.496)
    alpha=base._saturate(m,-609,700,op(m,mul,-925,675,fade,None,const_b=21.))
    assert link(op(m,mul,-260,651,alpha,None,const_b=.75),'',prop.MP_OPACITY)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m
def water():
    if 'Sea_Physics' in current({'Sea_Physics'}):return
    mat=ripple()
    name='W06_SurfaceDrift'
    before=dirty();a=current({name}).get(name) or spawn(u.StaticMeshActor,name,[-496877,995104,-4498])
    a.modify();c=a.static_mesh_component;c.modify()
    c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Plane'))
    a.set_actor_scale3d(u.Vector(350,350,1))
    c.set_collision_profile_name('NoCollision');c.set_cast_shadow(False);c.set_material(0,mat)
    commit([a],before)
    print('TIDE_RIPPLE',dirty())
def place():
    from place_violet_detail import banks
    rows,doors=neighbourhood()
    key='W06_PCG_Courtyards'
    before=dirty();cur=current(set(rows)|set(doors)|{key})
    for k in doors:
        p=read('streets')['moves'][k][1]
        assert (cur[k].get_actor_location()-u.Vector(*p)).length()<1,k
    yield from apply_meshes(cur,before,rows,'courtyards')
    yield from banks(cur,before,key,'yardpcg','PCG_W06_YardBeds',2,'yard_saved')
def court(i):
    m=Mesh(2504+i);q=m.rng
    s=1 if i%2 else -1
    # Origin is the centre of the doorstep. Keep the 2.8 m walking lane open.
    for j in range(7):
        for k in range(7):
            m.box(q.choice(['Marl','Marl','Reef','Bluestone']),(j*64+32,(k-3)*73,-47),(62,71,104),q.uniform(-.74,.74))
    for j in range(5):
        m.box('Pitch',(377+19*j,-12,7),(14,179,6))
    for t in [-1,1]:
        for j in range(7):
            m.box('Reef',(25+53*j,s*t*268,-44),(51,53,117))
    # Raised vegetable bed and relief drainage on the sunny side.
    shoe(m,'Pitch',(178,-s*195,43),(279,99,78),14,3)
    shoe(m,'Marl',(178,-s*195,79),(296,118,22),19,4)
    m.box('Pitch',(178,-s*195,91),(255,83,7))
    for x in (74,278):m.box('iron',(x,-s*195,45),(12,106,82))
    if i%3!=1:
        for j in range(8):
            x=37+j*49
            beam(m,'SaltOak',(x,310*s,-61),(x+q.uniform(-6,6),310*s,105+q.uniform(-14,14)),23,38)
        for z in [24,76]:m.box('oak',(209,s*304,z),(407,14,16))
    else:
        for j in range(4):
            m.box('Marl',(49+96*j,299*s,12),(94,59,141))
    art.post(m,408,301*s,218,-76,13)
    for z in [22,194]:ring(m,'copper',(408,301*s,z),16,4)
    art.lantern(m,408,301*s,222)
    if i//2==0:
        # Wash yard, low copper tub and washing line.
        m.tube('copper',(141,199*s,6),(141,199*s,76),49,63,18,'Verdigris')
        for z in [17,72]:ring(m,'iron',(141,199*s,z),49+z*.18,5)
        cable(m,(0,196*s,288),(407,301*s,198),28,3)
        for j in range(6):
            t=.11+.147*j;z=288-90*t-112*t*(1-t)
            size=q.randint(61,124)
            m.box(q.choice(['Sailcloth','Wine','Ochre','FadedBlue']),(407*t,(196+105*t)*s,z-size/2),(53,6,size),s*14)
    elif i//2==1:
        # Heating return and lagged pressure tank.
        m.tube('Verdigris',(109,s*199,7),(109,s*199,167),51,51,18,'copper')
        for z in (29,111,163):ring(m,'iron',(109,199*s,z),53,5)
        curved_pipe(m,'copper',[(112,199*s,167),(112,199*s,227),(9,199*s,227),(-14,199*s,185)],11)
        ring(m,'Wine',(181,199*s,105),32,5,16,'x')
        m.tube('iron',(149,s*199,105),(192,s*199,105),8,8,8)
        for j in range(5):
            a=2*pi*j/5
            beam(m,'Wine',(181,s*199,105),(181,s*199+32*sin(a),105+32*cos(a)),5)
        butt(m,291,204*s,6,36)
    elif i//2==2:
        for j in range(5):
            for k in range(5-j):
                y=s*(162+22*k+11*j)
                m.tube('Pitch',(56,y,18+20*j),(286+q.uniform(-18,20),y,18+20*j),11,11,8,'SaltOak')
        for x in (47,289):
            art.post(m,x,s*248,209,-21,10)
            beam(m,'SaltOak',(x,248*s,118),(x,159*s,193),13)
        for j in range(9):beam(m,'Shale',(25+34*j,308*s,217),(25+34*j,115*s,178),33,16)
    elif i//2==3:
        for x in [46,231]:
            for y in [156,239]:m.box('Pitch',(x,y*s,53),(18,18,98))
        m.box('SaltOak',(139,200*s,102),(237,113,16))
        for x in (92,131,187):
            m.tube('copper',(x,s*196,111),(x,s*196,148),16,12,12,'Pitch')
        butt(m,314,202*s,6,38)
    else:
        crate(m,121,195*s,9,'SaltOak')
        for z in range(13,86,8):ring(m,'wood',(268,s*190,z),45,5)
        for z in range(113,169,9):ring(m,'wood',(132,s*201,z),36,5)
    publish('DockCourt%d'%i,m)

def neighbourhood():
    import struct
    from build_w06_relief import plants
    init()
    for k,data in {
      'Marl':((.059,.055,.046),(.265,.221,.162),False,.71,0),
      'Shale':((.025,.032,.039),(.127,.158,.152),False,.62,.08),
      'Sailcloth':((.25,.182,.123),(.585,.516,.381),True,.89,0)}.items():
        art.pal[k]=coat(k,*data)
    for i in range(10):court(i)
    pts=[];rows={};doors={};q=Random(139)
    for name,(_,p,yaw)in read('streets')['moves'].items():
        if not name.startswith(('L1_Cabin_','L1_House_')):continue
        ang=yaw*pi/180;dx=cos(ang);dy=sin(ang)
        def at(x,y):
            return (p[0]+x*dx-y*dy,p[1]+x*dy+y*dx)
        start=320 if 'Cabin' in name else 390
        i=q.randrange(10);s=1 if i%2 else -1
        origin=at(start,0)
        rows['W06_Yard_'+name]=['W06_DockCourt%d'%i,[*origin,p[2]],yaw,True]
        for j in range(10):
            x,y=at(start+77+50*(j%5)+q.uniform(-8,8),-s*195+(j//5-.5)*43)
            pts.append([x,y,p[2]+94,q.uniform(0,360)])
        x,y=at(start+439,0)
        doors[name]=((x+496877)/100,(y-995104)/100)
    (src/'YardThyme.scroll').write_bytes(b''.join(struct.pack('<ffff',*p)for p in pts))
    limits=dict(count=len(pts),lo=[min(c)for c in list(zip(*pts))[:3]],hi=[max(c)for c in list(zip(*pts))[:3]])
    (src/'yardpcg.json').write_text(json.dumps(dict(YardThyme=limits)))
    plants('PCG_W06_YardBeds','yardpcg')
    (src/'courtyards.json').write_text(json.dumps(rows))
    return rows,doors

def pavement(m,line,width,curb=False):
    q=m.rng
    for (x,y),(X,Y) in zip(line,line[1:]):
        dx=X-x;dy=Y-y;d=hypot(dx,dy)
        if d<.08:continue
        n=max(1,round(d/.82));nx=-dy/d;ny=dx/d
        def at(t,w,h=0):
            x1=x+t*dx+nx*w;y1=y+t*dy+ny*w
            return x1*100,y1*100,height('harbour',x1,y1)+h
        for j in range(n):
            start=j/n;end=(j+1)/n
            w=width*.5+q.uniform(-.07,.07)
            mid=at((start+end)/2,0,-109)
            # Single top layer of worn flags resting on the existing terrain.
            count=round(width/.66)+(j%2)
            for k in range(count):
                lo=w*(k*2/count-1)+.012;hi=w*((k+1)*2/count-1)-.012
                z=q.uniform(3,4.4)+(1 if curb else 0)
                c='Shale' if curb and k in (0,count-1) else q.choice(['Marl','Reef','Reef','Marl','Bluestone'])
                m.face(c,[at(t,u,z) for t,u in [(start+.01/d,lo),(end,lo),(end,hi),(start+.01/d,hi)]],mid)
            if curb and j%5==1:
                for s in [-1,1]:
                    beam(m,'Pitch',at(start,s*(w-.2),7),at(end,s*(w-.2),7),11,3)
def alleys():
    init()
    for k in ('Marl','Shale','Sailcloth'):art.pal[k]=u.load_asset(dest+'/M_W06_'+k)
    rows={};paths=[];centres=[]
    moves=read('streets')['moves']
    for k,(_,p,yaw)in moves.items():
        if not k.startswith(('L1_House_','L1_Cabin_')):continue
        x,y=(p[0]+496877)/100,(p[1]-995104)/100
        centres.append((x,y))
        h=7.6 if 'Cabin' in k else 8.3
        a=yaw*pi/180
        paths.append((x+h*cos(a),y+h*sin(a)))
    for k,v in read('actors').items():
        if k.startswith('L1_') and k not in moves and '_Room' not in k and 'Lamp' not in k:
            centres.append(((v['pos'][0]+496877)/100,(v['pos'][1]-995104)/100))
    for k,(_,p,yaw,_)in read('basin').items():
        if 'DockWorks' in k:centres.append(((p[0]+496877)/100,(p[1]-995104)/100))
    def valid(p):
        return min(hypot(p[0]-x,p[1]-y) for x,y in centres)>6.6
    def add(i,m):
        name='W06_SaltLane%d'%i
        publish(name[4:],m)
        rows[name]=[name,[-496877,995104,0],0,False]
    # Two irregular streets following the bay. Break around pre-existing buildings.
    curb=[]
    for i,r in enumerate((220,256)):
        for j in range(3):
            m=Mesh(8856+i*45+j)
            def bend(t):return polar(r+1.75*sin(t*.234+i)+1.4*cos(t*.307),t)
            for t in range(6+j*56,62+j*56):
                pts=[bend(t+f*.25) for f in range(5)]
                if not all(map(valid,pts)):continue
                pavement(m,pts,3.8,True);curb.extend(pts[::2])
            add(3*i+j,m)
    for i in range(0,len(paths),11):
        m=Mesh(4618+i)
        for x,y in paths[i:i+11]:
            angle=degrees(atan2(-y,x))
            options=curb+paths+[polar(r,angle) for r in [184,287]]
            for X,Y in sorted(options,key=lambda z:hypot(z[0]-x,z[1]-y)):
                d=hypot(X-x,Y-y)
                if d<1.6 or d>39:continue
                shift=m.rng.uniform(-.11,.11)
                line=[(x+(X-x)*t+(Y-y)*sin(pi*t)*shift,y+(Y-y)*t-(X-x)*sin(pi*t)*shift) for t in (0,.18,.39,.61,.8,1)]
                if not all(map(valid,line[1:-1])):continue
                if max(abs(height('harbour',*a)-height('harbour',*b))for a,b in zip(line,line[1:]))>d*5:continue
                pavement(m,line,1.94);break
        if m.parts:add(6+i//11,m)
    (src/'saltlanes.json').write_text(json.dumps(rows))
    return rows
def streets():
    rows=alleys()
    before=dirty();cur=current(set(rows))
    yield from apply_meshes(cur,before,rows,'saltlanes')
