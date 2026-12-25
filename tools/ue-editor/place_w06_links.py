"""Pedestrian courts and service furniture along W06 dock streets."""
import sys,time,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from build_tide import *
from place_violet import install,world,tag
def pump(i):
    m=Mesh(991+i)
    for k in range(3):
        m.tube(['Reef','Marl','Shale'][k],(0,0,k*11-54),(0,0,k*11+11),141-13*k,138-13*k,12)
    if i==0:
        # Common well with an offset hand pump, valve and catch basin.
        m.tube('Verdigris',(0,0,31),(0,0,226),38,22,18,'copper')
        for z,r in [(36,41),(123,33),(208,27)]:ring(m,'gold',(0,0,z),r,5)
        curved_pipe(m,'copper',[(0,0,146),(84,0,146),(84,0,108)],11)
        m.tube('Reef',(78,0,24),(78,0,69),38,48,18,'teal')
        ring(m,'Marl',(78,0,71),48,8,18)
        beam(m,'Pitch',(-138,0,103),(0,0,193),14)
        ring(m,'copper',(0,29,186),17,4,12,'y')
        art.lantern(m,0,0,227)
    elif i==1:
        # Tarred signal mast, maintenance bands and double gas lanterns.
        m.tube('iron',(0,0,26),(0,0,499),28,10,14,'gold')
        for s in (-1,1):
            curved_pipe(m,'Verdigris',[(0,0,352),(s*37,0,432),(s*121,0,432),(s*121,0,397)],8)
            art.lantern(m,s*121,0,317)
            m.box('SaltOak',(s*73,0,244+s*23),(126,18,36),0,3*s)
            for j in range(4):m.box('gold',(s*(43+j*18),0,244+s*23),(8,21,6+j*3))
        for z in [56,96,329,452]:ring(m,'copper',(0,0,z),28-z*.035,4)
        m.tube('gold',(0,0,495),(0,0,551),14,1,12)
    else:
        for j in [-1,1]:
            m.box('iron',(j*69,0,59),(26,88,77))
            m.box('Pitch',(j*69,45,103),(17,19,131))
        for j in range(4):m.box('SaltOak',(0,j*22-34,89),(210,20,11))
        for z in [124,149]:m.box('SaltOak',(0,39,z),(213,12,21))
        for s in [-1,1]:ring(m,'Verdigris',(s*93,0,113),26,5,16,'x')
    publish('QuayFixture%d'%i,m)

def build():
    init()
    for k in ('Marl','Shale','Sailcloth'):art.pal[k]=u.load_asset(dest+'/M_W06_'+k)
    for i in range(3):pump(i)
    lines=read('yard_links');rows={};q=Random(7491)
    assert len(lines)==71
    occupied=[]
    for k,(_,p,t) in read('streets')['moves'].items():
        if k.startswith('L1_'):occupied.append(((p[0]+496877)/100,(p[1]-995104)/100))
    for k,v in read('actors').items():
        if k.startswith('L1_') and '_Room' not in k:occupied.append(((v['pos'][0]+496877)/100,(v['pos'][1]-995104)/100))
    for k,(_,p,_,_)in read('basin').items():
        if 'DockWorks'in k:occupied.append(((p[0]+496877)/100,(p[1]-995104)/100))
    occupied.extend(v[0]for v in lines.values())
    centres={tuple(map(round,p)) for line in lines.values() for p in line}
    spots=[];index=0
    for i,(k,line)in enumerate(lines.items()):
        if i%6==0:m=Mesh(712+i)
        # Fair the raster route twice. Stagger the joints of the stone courses.
        for _ in range(2):
            if len(line)>2:line=[line[0]]+[[(a+2*b+c)/4 for a,b,c in zip(line[j-1],line[j],line[j+1])] for j in range(1,len(line)-1)]+[line[-1]]
        for j,((x,y),(X,Y))in enumerate(zip(line,line[1:])):
            d=hypot(X-x,Y-y)
            if d<.01:continue
            u0=(Y-y)/d;v0=(x-X)/d
            w=(1.61 if 'Works'in k else 1.07)+.19*cos(j*.28+i)
            def point(t,f,z):
                U=x+t*(X-x)+f*u0;V=y+t*(Y-y)+f*v0
                return U*100,V*100,height('harbour',U,V)+z
            mid=point(.5,0,-59)
            for t in range(4):
                z=q.uniform(6.6,7.6)
                f=w*(t/2-1)
                m.face(q.choice(['Reef','Shale','Marl','Marl','Reef']),[point(a,b,z) for a,b in [(-.02,f),(.99,f),(.99,f+w/2-.012),(-.02,f+w/2-.012)]],mid)
            for s in (-1,1):
                m.face('Reef',[point(t,s*f,z) for t,f,z in [(0,w,7),(1,w,7),(1,w+.23,1),(0,w+.23,1)]],mid)
            if j%11!=6:continue
            for sign in (-1,1):
                a=x+sign*u0*4.6;b=y+sign*v0*4.6
                if not 191<hypot(a,b)<282:continue
                if min(hypot(a-X1,b-Y1)for X1,Y1 in occupied)<10:continue
                if any(hypot(a-U,b-V)<19 for U,V in spots):continue
                if any((round(a)+du,round(b)+dv)in centres for du in range(-2,3)for dv in range(-2,3)):continue
                if min(abs(hypot(a,b)-r)for r in (220,256))<5:continue
                spots.append((a,b))
                style=[1,2,1,0,2][len(spots)%5]
                rows['W06_Fixture%02d'%len(spots)]=['W06_QuayFixture%d'%style,[*xy('harbour',a,b),height('harbour',a,b)],degrees(atan2(Y-y,X-x))+(180 if sign<0 else 0),True]
                break
        if (i%6==5 or i==len(lines)-1) and m.parts:
            name='YardWay%02d'%index
            publish(name,m);index+=1
            rows['W06_'+name]=['W06_'+name,[-496877,995104,0],0,False]
    print('LINK_BUILD',index,len(spots))
    (src/'linkages.json').write_text(json.dumps(rows))
    return rows
def work():
    assert world.get_name()=='Province_West'
    inventory={k for k in read('actors') if k.startswith('L1_')}
    live=current(inventory)
    print('LINK_LOAD',len(inventory),len(inventory-set(live)),sum(live[k].get_editor_property('is_spatially_loaded') for k in inventory if k in live))
    before=dirty();sel=actors.get_selected_level_actors()
    try:
        rows=build()
        yield from apply_meshes(current(set(rows)),before,rows,'linkages')
    finally:actors.set_selected_level_actors(sel)
    print('LINK_DONE',len(rows),dirty()-before)
    ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
    d=read('courtyards')
    for j in [3,21,8]:
        _,p,y,_=d['W06_Yard_L1_House_%02d'%j];t=math.radians(y+19)
        ed.set_level_viewport_camera_info(u.Vector(p[0]+1830*cos(t),p[1]+1830*sin(t),p[2]+818),u.Rotator(pitch=-22,yaw=y+201))
        start=time.monotonic()
        while time.monotonic()-start<4:yield
        u.SystemLibrary.execute_console_command(world,'HighResShot 1 filename='+str(src/('link%d.png'%j)).replace(chr(92),'/'))
        start=time.monotonic()
        while time.monotonic()-start<2:yield
    print('LINK_VIEWS')
if __name__=='__main__':install(work)

