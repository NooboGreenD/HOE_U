"""Independent standard-gauge passenger, mail and freight modules.
Run through Blender; one source .blend and FBX per part, no UE operations.
"""
import sys,math,random,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_core import *
from build_loco import sidepanel,frame_window,couplers,buffers,bogie,ringbolts

def frame(b,length,width=2.90):
    # bogie pivot yaw envelopes are at the centerline, chassis girders on outward dry area
    for y in (-.43,.43):b.box('BlackIron',(0,y,1.08),(length-.70,.19,.32))
    b.plate('BlackIron',(0,0,1.28),(length-.64,width,.12),.05)
    for x in (-length/2+.34,length/2-.34):
        b.plate('IronOxide',(x,0,1.0),(.30,width,.28),.045)
        buffers(b,x+(0.10 if x>0 else -.10),1.85)
    # ladder rungs, end brake pipes, collision proxies are engine-side
    for side in (-1,1):
        for x in (-length/2+.70,length/2-.70):
            b.path('BlackIron',[(x,side*1.25,1.25),(x,side*1.44,.75),(x+.18,side*1.44,.75)],.035,10)

def seat(b,x,y,orientation=1,width=.96,bench=True):
    # orientation=+1 faces +X: back is -X; leave feet in front
    b.plate('WoodDark',(x,y,1.67),(.49,width,.10),.035)
    b.plate('Leather',(x,y,1.75),(.47,width-.05,.15),.055)
    b.plate('Leather',(x-.24*orientation,y,2.13),(.13,width-.04,.80),.05)
    for sy in (-1,1):
        yy=y+sy*(width*.5-.07)
        b.beam('BlackIron',(x-.13,yy,1.34),(x-.13,yy,1.66),.045,.04)
        b.beam('BlackIron',(x+.13,yy,1.34),(x+.13,yy,1.66),.045,.04)
        b.tube('Brass',(x-.22*orientation,yy,1.84),(x+.18*orientation,yy,1.84),.024,n=10)
        b.tube('Brass',(x+.18*orientation,yy,1.84),(x+.18*orientation,yy,1.72),.021,n=10)
    if bench:b.box('WoodDark',(x-.246*orientation,y,2.09),(.14,.02,.69))

def ceiling_lamps(b,length):
    for i in range(7):
        x=-length*.35+i*length*.7/6
        b.tube('BlackIron',(x,0,4.015),(x,0,3.58),.035,.035,16)
        b.tube('Brass',(x,0,3.58),(x,0,3.39),.105,.075,16)
        b.tube('Lamp',(x,0,3.39),(x,0,3.34),.085,.06,18)
        b.ring('IronOxide',(x,0,3.35),0,.072,.012,'z',20)

def passenger(kind):
    reset(); c=col('10 Standard Passenger / Mail'); parts=[]; b=Mesh()
    if kind=='DayCoach':
        length=21.; pref='StdDayCoach'; paint='GreenEnamel'; win_n=9
    elif kind=='CompartmentCoach':
        length=21.; pref='StdCompartmentCoach'; paint='MaroonEnamel';win_n=8
    elif kind=='MailCoach':
        length=18.; pref='StdMailCoach'; paint='MailOchre';win_n=5
    half=length/2; x0=-half+.60; x1=half-.60
    frame(b,length)
    floor=1.36; roof_spring=3.65; width=2.94; ywall=1.39
    # individual plank joints and central open tread
    for i in range(int((x1-x0)/.245)):
        xx=x0+.125+i*.245
        b.box('WoodDark',(xx,0,floor-.025),(.237,2.75,.05))
    # real openings in the side walls. Vestibule holes maintained.
    innerL=x0+1.26; innerR=x1-1.26
    wins=[]; pitch=(innerR-innerL)/win_n
    for i in range(win_n):
        xx=innerL+pitch*(i+.5); w=min(1.05,pitch-.25)
        wins.append((xx-w/2,xx+w/2,2.10,3.22))
    # Mail loading openings replace center pair, one wide doorway on each side.
    mail_open=None
    if kind=='MailCoach':
        mail_open=(-1.08,1.08,1.42,3.49)
        wins=[w for w in wins if w[1]<mail_open[0]-.05 or w[0]>mail_open[1]+.05]
        wins.append(mail_open)
    for s in (-1,1):
        y=s*ywall
        doorL=(x0+.18,x0+1.09,floor+.015,3.40)
        doorR=(x1-1.09,x1-.18,floor+.015,3.40)
        holes=sorted([doorL]+wins+[doorR],key=lambda q:q[0])
        sidepanel(b,paint,x0,x1,y,floor,3.65,holes,.11)
        # horizontal cladding seams and brass belt strips with actual opening breaks
        for z in (1.51,1.67,1.84,2.02,3.35,3.48,3.56):
            cursor=x0
            for a,bb,lo,hi in holes:
                if lo<z<hi:
                    if a>cursor:b.box('Brass' if z in (2.02,3.35) else paint,((cursor+a)/2,s*1.451,z),(a-cursor,.018,.021))
                    cursor=bb
            if cursor<x1:b.box('Brass' if z in (2.02,3.35) else paint,((cursor+x1)/2,s*1.451,z),(x1-cursor,.018,.021))
        for a,w,lo,hi in wins:
            if mail_open and (a,w,lo,hi)==mail_open:continue
            frame_window(b,a,w,s*1.456,lo,hi,'Brass',True,True)
            b.box('WoodDark',((a+w)/2,s*1.462,1.80),(w-a-.06,.032,.24))
            for xx in (a+.06,w-.06):
                b.rivet('Brass',(xx,s*1.481,1.81),(0,s,0),.019,.011)
        # Raised metal mullion panels, bolts and discreet blank class/name plates.
        for i in range(1,win_n):
            xx=innerL+pitch*i
            if mail_open and mail_open[0]-.13<xx<mail_open[1]+.13:continue
            if any(a-.11<xx<bb+.11 and lo<3.2 and hi>2.1 for a,bb,lo,hi in holes):continue
            b.box('WoodDark',(xx,s*1.456,2.71),(.084,.032,1.22))
            for zz in (2.12,3.28):b.rivet('Brass',(xx,s*1.481,zz),(0,s,0),.020,.012)
        for xx in (x0+1.35,x1-1.35):
            b.plate('Brass',(xx,s*1.477,1.88),(.30,.026,.13),.012)
        for a,w,lo,hi in (doorL,doorR):
            for x in (a,w):b.box('Brass',(x,s*1.47,(lo+hi)/2),(.045,.065,hi-lo))
            b.box('Brass',((a+w)/2,s*1.47,hi),(w-a,.065,.045))
            for xx in (a-.06,w+.06):
                b.tube('Brass',(xx,s*1.52,1.0),(xx,s*1.52,2.9),.022,n=12)
            for k in range(3):b.box('BlackIron',((a+w)/2,s*(1.46+k*.028),1.24-k*.28),(w-a+.02,.18,.05))
        # underframe equipment: battery/sand box, brake cylinder pipe and rods
        b.plate('BlackIron',(-length*.13,s*.82,1.00),(1.24,.47,.42),.045)
        b.plate('IronOxide',(length*.14,s*.83,.99),(1.06,.40,.39),.04)
        for xx in (-length*.13-.38,-length*.13+.38):b.box('Steel',(xx,s*1.06,1.0),(.064,.035,.34))
        b.path('IronOxide',[(-half+.93,s*.72,.98),(-half+.82,s*.72,1.19),(half-.82,s*.72,1.19),(half-.93,s*.72,.98)],.027,10)
    # end walls: central 0.96m intercar aperture and end doors separate; not connected to gameplay yet.
    for s in (-1,1):
        x=s*(half-.64)
        for yy in (-.98,.98):b.box(paint,(x,yy,2.48),(.10,.82,2.22))
        b.box('BlackIron',(x,0,3.47),(.10,1.18,.34))
        for yy in (-.50,.50):
            b.box('Brass',(x+s*.065,yy,2.43),(.05,.06,2.05))
        b.plate('BlackIron',(x+s*.12,0,1.32),(.28,1.06,.08),.035)
        # Fill roof-end arch without obstructing the passage. Small canvas bellows and bridge footplate.
        arch=[(1.38*cos(q*pi/24),3.65+.40*sin(q*pi/24)) for q in range(24,-1,-1)]
        v=[(x+dx,y,z) for dx in (-.045,.045) for y,z in arch]; n=len(arch)
        b.add(v,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],paint)
        for yy in (-.59,.59):
            b.box('WoodDark',(x+s*.22,yy,2.43),(.36,.20,2.06))
            for k in range(6):
                xx=x+s*(.07+k*.054); b.box('BlackIron',(xx,yy,2.43),(.021,.235,2.08))
        b.box('BlackIron',(x+s*.22,0,3.49),(.36,1.38,.16))
        b.plate('Steel',(x+s*.26,0,1.365),(.46,1.04,.06),.035)
        for yy in (-.5,.5):b.tube('Brass',(x+s*.41,yy,1.41),(x+s*.41,yy,2.39),.02,n=10)
        for yy in (-1.20,1.20):
            b.plate('Brass',(x+s*.10,yy,2.56),(.16,.19,.28),.025)
            b.tube('RedLamp',(x+s*.19,yy,2.56),(x+s*.201,yy,2.56),.067,n=18)
    # interiors
    if kind=='DayCoach':
        for i in range(10):
            x=-7.55+i*1.68
            for s in (-1,1):
                seat(b,x,s*.866,orientation=-1 if i>=5 else 1,width=.94)
        for y in (-1.17,1.17):
            b.box('BlackIron',(0,y,3.34),(16.6,.33,.06))
            for x in [-7.8+i*1.75 for i in range(10)]:b.beam('Brass',(x,y,3.36),(x,y*1.08,3.55),.025,.022)
    elif kind=='CompartmentCoach':
        # Asymmetric corridor on -Y: center -0.91, width ~0.88. Compartments +Y.
        for i in range(7):
            x=-7.85+i*2.60
            # opposing seats inside each compartment, green leather or textile seat
            seat(b,x-.92,.48,1,width=1.50,bench=True)
            seat(b,x+.92,.48,-1,width=1.50,bench=True)
            if i<6:b.box('WoodDark',(x+1.3,.52,2.45),(.085,1.70,2.18))
            # corridor partition with true opening 0.78m
            a=x-1.20; bb=x+1.20
            for xa,xb in [(a,x-.39),(x+.39,bb)]:
                b.box('WoodDark',((xa+xb)/2,-.37,2.46),(xb-xa,.08,2.20))
            b.box('WoodDark',(x,-.37,3.43),(.78,.08,.23))
            b.tube('Brass',(x-.39,-.40,1.37),(x-.39,-.40,3.31),.019,n=10)
            b.tube('Brass',(x+.39,-.40,1.37),(x+.39,-.40,3.31),.019,n=10)
    else:
        rng=random.Random(479)
        # sorting counter in forward half, central clear aisle > 0.9m
        for s in (-1,1):
            y=s*1.02
            for x in (-5.85,-4.1,-2.36,2.8,4.55,6.27):
                if s>0 and abs(x-4.55)<.01:continue
                b.box('WoodDark',(x,y,2.12),(1.30,.53,1.55))
                # separate shelf pigeonholes and post bags
                for z in (1.48,1.97,2.46):
                    b.box('Wood',(x,s*.91,z),(1.28,.72,.055))
                    for dx in (-.35,.35):
                        b.box('WoodDark',(x+dx,s*.91,z+.17),(.05,.65,.34))
                for dx in (-.40,0,.4):
                    zz=1.72+rng.uniform(-.02,.04)
                    b.plate('Canvas',(x+dx,s*.82,zz),(.29,.29,.45),.06)
            b.box('Wood',(-5.03,s*.81,2.62),(2.65,.85,.065))
        b.plate('Wood',(4.55,.97,2.16),(1.34,.65,.075),.03)
        for x in (4.00,5.08):b.box('WoodDark',(x,.97,1.76),(.085,.45,.72))
    # arched roof kept a separate rigid mesh for examination/interior access
    roof=Mesh();roof.roof('BlackIron',x0-.06,x1+.06,1.48,roof_spring,.43,.075,40)
    ceiling_lamps(roof,length)
    for j in range(1,8):
        xx=x0+j*(x1-x0)/8
        roof.path('IronOxide',[(xx,1.482*cos(k*pi/24),roof_spring+.018+.43*sin(k*pi/24)) for k in range(25)],.020,8)
    for x in (-length*.28,0,length*.28):
        roof.tube('BlackIron',(x,0,4.08),(x,0,4.16),.15,.12,18)
        roof.plate('IronOxide',(x,0,4.19),(.30,.30,.05),.04)
    parts.append(b.obj(f'SM_{pref}_Body',(0,0,0),c))
    parts.append(roof.obj(f'SM_{pref}_Roof',(0,0,roof_spring),c))
    doors=[]
    # all vestibule doors modeled open (pivot vertical near window side).
    for s,tag in [(-1,'Left'),(1,'Right')]:
        for x,tag2 in [(x0+.17,'Rear'),(x1-.18,'Front')]:
            m=Mesh(); y=s*1.39
            # a hinged door open 90 degrees inward along Y; clear area between jambs.
            m.box(paint,(x,y-s*.405,2.38),(.085,.81,2.04))
            m.box('WoodDark',(x+.053,y-s*.405,1.89),(.024,.70,.70))
            m.box('Glass',(x+.053,y-s*.405,2.84),(.018,.58,.64))
            for yy in (y-s*.75,y-s*.06):m.box('Brass',(x+.057,yy,2.83),(.026,.034,.70))
            for zz in (2.49,3.17):m.box('Brass',(x+.057,y-s*.405,zz),(.026,.70,.038))
            m.tube('Brass',(x+.065,y-s*.68,2.17),(x+.065,y-s*.54,2.17),.025,n=12)
            ob=m.obj(f'SM_{pref}_Door_{tag}_{tag2}',(x,y,1.36),c);parts.append(ob);doors.append({'part':ob.name,'pivot_m':[x,y,1.36],'axis':'Z','default':'open','close_delta_deg':90*s*(-1 if tag2=='Rear' else 1),'clear_width_m':.91})
        if mail_open:
            # sliding parcel-loading door drawn in open position along X, independent mesh
            m=Mesh();x=2.23; y=s*1.48
            m.box(paint,(x,y,2.44),(2.14,.11,2.08))
            for xx in (x-1.06,x+1.06):m.box('Brass',(xx,y+s*.067,2.44),(.060,.028,2.08))
            for zz in (1.44,2.10,3.44):m.box('IronOxide',(x,y+s*.071,zz),(2.14,.034,.06))
            m.tube('Brass',(x-0.8,y+s*.07,2.26),(x-.50,y+s*.07,2.26),.027,n=12)
            ob=m.obj(f'SM_{pref}_CargoDoor_{tag}',(x,s*1.54,1.40),c);parts.append(ob);doors.append({'part':ob.name,'pivot_m':[x,s*1.54,1.4],'axis':'X','default':'open','close_delta_m':-2.23,'clear_width_m':2.16})
    bg=[]
    for tag,x in [('Front',length*.32),('Rear',-length*.32)]:
        obs,meta=bogie(pref,tag,x,2.10,.50,c);parts+=obs; bg.append(meta)
    parts+=couplers(pref,half,c)
    man={'role':kind,'length_pin_to_pin_m':length,'coupler_pins_m':[[half,0,1],[-half,0,1]],'bogies':bg,'doors':doors,'roof':'separate, static gameplay default','interior':{'floor_top_z_m':floor,'day_seats':40 if kind=='DayCoach' else None,'compartments':7 if kind=='CompartmentCoach' else None,'standing_aisle_width_m':.79 if kind!='CompartmentCoach' else .83,'vestibule_entry_width_m':.91,'remarks':'physical seating/boarding not tested in UE; visual geometry only'}}
    dest=export_modules(kind,parts,man); cam=stage_scene(length); save_scene(dest,kind);render_views(dest,cam,length,['side','three'])
    # actual top interior proof by hiding roof, not a fictional render
    roof_obj=next(o for o in parts if o.name.endswith('_Roof'));roof_obj.hide_render=True
    render_views(dest,cam,length,['top','interior'])
    from pathlib import Path
    import os; os.replace(dest/'top.png',dest/'interior_top.png')
    roof_obj.hide_render=False
    return dest

def freight(kind):
    reset(); c=col('10 Standard Freight');parts=[];b=Mesh()
    if kind=='Boxcar':
        length=15.;pref='StdBoxcar';role='Covered freight wagon';paint='IronOxide'
    elif kind=='Flatcar':
        length=16.;pref='StdFlatcar';role='Timber and sleepers flatcar';paint='BlackIron'
    else:
        length=13.;pref='StdGondola';role='Open ore / bulk cargo wagon';paint='IronOxide'
    half=length/2
    frame(b,length,2.85)
    floor=1.35; x0=-half+.65; x1=half-.65
    for i in range(int((x1-x0)/.29)):
        x=x0+.145+i*.29;b.box('WoodDark',(x,0,floor),(.282,2.70,.07))
    doors=[]
    if kind=='Boxcar':
        height=3.53; yw=1.38
        holes=[(-1.36,1.36,1.43,3.35)]
        for s in (-1,1):
            sidepanel(b,'Wood',x0,x1,s*yw,1.43,height,holes,.105)
            ss=1 if s>0 else -1
            for i in range(8):
                x=x0+i*(x1-x0)/7
                if -1.42<x<1.42:continue
                b.box('IronOxide',(x,s*1.448,2.46),(.12,.081,2.09))
                for z in (1.58,2.20,2.82,3.40):b.rivet('Steel',(x,s*1.499,z),(0,ss,0),.022,.012)
            for z in (1.55,3.37,3.55):
                for a,bb in [(x0,-1.36),(1.36,x1)]:
                    b.box('IronOxide',((a+bb)/2,s*1.455,z),(bb-a,.09,.075))
            # vertical plank seams plus top/bottom edges create tangible cladding rather than a flat painted sheet
            for i in range(int((x1-x0)/.26)):
                xx=x0+i*.26
                if -1.38<xx<1.38:continue
                b.box('WoodDark',(xx,s*1.437,2.46),(.014,.025,2.00))
            b.box('BlackIron',(0,s*1.50,3.42),(x1-x0,.095,.07))
            # separate open sliding door (pivot at own center)
            d=Mesh(); x=2.81
            d.box('Wood',(x,s*1.48,2.40),(2.72,.13,1.97))
            for xx in (x-1.32,x+1.32):d.box('IronOxide',(xx,s*1.555,2.40),(.11,.04,1.97))
            for zz in (1.47,2.4,3.33):d.box('IronOxide',(x,s*1.555,zz),(2.72,.045,.095))
            d.beam('IronOxide',(x-1.27,s*1.555,1.52),(x+1.27,s*1.555,3.28),.10,.045)
            d.path('Steel',[(x-1.06,s*1.555,2.30),(x-1.07,s*1.575,2.30),(x-.78,s*1.575,2.30),(x-.78,s*1.555,2.30)],.027,10)
            ob=d.obj(f'SM_{pref}_SlidingDoor_{"L" if s<0 else "R"}',(x,s*1.53,1.43),c);parts.append(ob);doors.append({'part':ob.name,'default':'open','axis':'X','close_delta_m':-x,'doorway_width_m':2.72})
        for x in (x0,x1):
            b.box('WoodDark',(x,0,2.48),(.11,2.78,2.10))
            for y in (-1.23,-.52,.52,1.23):b.box('IronOxide',(x,y,2.48),(.18,.10,2.10))
        roof=Mesh();roof.roof('BlackIron',x0-.12,x1+.12,1.47,3.52,.41,.075,36)
        for i in range(7):
            x=x0+i*(x1-x0)/6;roof.path('IronOxide',[(x,1.48*cos(k*pi/24),3.535+.41*sin(k*pi/24)) for k in range(25)],.025,8)
        parts.append(roof.obj(f'SM_{pref}_Roof',(0,0,3.52),c))
    elif kind=='Flatcar':
        for s in (-1,1):
            y=s*1.35
            b.box('BlackIron',(0,y,1.36),(x1-x0,.12,.19))
            for i in range(6):
                x=x0+.65+i*(x1-x0-1.30)/5
                b.plate('IronOxide',(x,y,1.58),(.29,.23,.47),.035)
                b.beam('BlackIron',(x,y,1.76),(x,y,2.80),.13,.14)
                for zz in (1.65,1.82):b.rivet('Steel',(x,y+s*.125,zz),(0,s,0),.027,.015)
                b.tube('Brass',(x,y,2.80),(x,y,2.85),.080,n=12)
        # pair removable load stakes and chain anchor hardware 
        for x in (x0,x1):
            b.box('IronOxide',(x,0,1.80),(.20,2.75,.84))
            for yy in (-1.12,-.50,.50,1.12):b.box('BlackIron',(x,yy,1.80),(.26,.17,.88))
        # Optional timber stack, physically bounded by stakes and removable.
        load=Mesh(); rng=random.Random(72)
        for row,n in [(0,7),(1,6),(2,5)]:
            for i in range(n):
                y=(i-(n-1)/2)*.34; z=1.53+row*.29; r=rng.uniform(.145,.177)
                a=x0+.43+rng.uniform(0,.27); e=x1-.43-rng.uniform(0,.27)
                load.tube('WoodDark',(a,y,z),(e,y,z),r,r*rng.uniform(.90,.99),18)
                for xx,sg in [(a,-1),(e,1)]:
                    load.tube('Wood',(xx+sg*.002,y,z),(xx+sg*.018,y,z),r*.92,n=24)
                    for rr in (r*.30,r*.58,r*.80):
                        load.ring('WoodDark',(xx+sg*.020,y,z),0,rr,.0025,'x',20)
                for xx in [a+.35,e-.35]:
                    load.ring('WoodDark',(xx,y,z),0,r,.007,'x',18)
        for xx in (-length*.25,length*.25):
            for side in (-1,1):
                load.beam('BlackIron',(xx,side*1.15,1.42),(xx,side*.91,2.30),.052,.035)
            load.beam('BlackIron',(xx,-.91,2.30),(xx,.91,2.30),.052,.036)
        parts.append(load.obj(f'SM_{pref}_Payload_Timber',(0,0,floor),c))
    else:
        # open gondola, panel sections, sloped braces. Removable material payload mesh.
        for s in (-1,1):
            y=s*1.37
            b.box('IronOxide',(0,y,2.08),(x1-x0,.12,1.42))
            b.box('BlackIron',(0,y,2.83),(x1-x0,.16,.12))
            for i in range(8):
                x=x0+(x1-x0)*i/7
                b.box('BlackIron',(x,y+s*.085,2.08),(.12,.10,1.46))
                if i<7:
                    x2=x+(x1-x0)/7
                    b.beam('IronOxide',(x+.11,y+s*.11,1.42),(x2-.11,y+s*.11,2.75),.11,.07)
                for zz in (1.52,2.10,2.73):b.rivet('Steel',(x,y+s*.138,zz),(0,s,0),.025,.011)
        for x in (x0,x1):
            b.box('IronOxide',(x,0,2.10),(.13,2.74,1.47))
            for y in (-1.18,0,1.18):b.box('BlackIron',(x,y,2.10),(.20,.11,1.47))
        # removable ore payload (non-loaded default exists separately; payload mass gameplay TBD)
        rng=random.Random(43); cargo=Mesh()
        def oreheight(x,y): return 2.04+.41*(1-(abs(y)/1.20)**2)+.06*sin(x*2.1)+.04*cos(x*3.1+y*4.4)
        nx,ny=54,20;verts=[]
        for i in range(nx+1):
            for j in range(ny+1):
                x=x0+.15+(x1-x0-.30)*i/nx;y=-1.20+j*2.40/ny
                verts.append((x,y,oreheight(x,y)+rng.uniform(-.07,.08)))
        fs=[]
        for i in range(nx):
            for j in range(ny):
                k=i*(ny+1)+j; fs.extend([(k,k+ny+1,k+1),(k+1,k+ny+1,k+ny+2)])
        cargo.add(verts,fs,'StoneOre')
        for k in range(420):
            x=rng.uniform(x0+.25,x1-.25);y=rng.uniform(-1.13,1.13);z=oreheight(x,y)+rng.uniform(.0,.06)
            m=rng.uniform(.095,.21)
            vs=[(x+m*cos(i*pi/4)*rng.uniform(.68,1.18),y+m*sin(i*pi/4)*rng.uniform(.68,1.18),z+rng.uniform(-.08,.08)) for i in range(8)]
            vs.extend([(x,y,z-.12),(x+.035,y-.02,z+.12)])
            cargo.add(vs,[(i,(i+1)%8,9) for i in range(8)]+[((i+1)%8,i,8) for i in range(8)],'StoneOre' if k%10 else 'Coal')
        parts.append(cargo.obj(f'SM_{pref}_Payload_Ore',(0,0,floor),c))
    parts.append(b.obj(f'SM_{pref}_Body',(0,0,0),c));bg=[]
    for tag,x in [('Front',length*.29),('Rear',-length*.29)]:
        obs,meta=bogie(pref,tag,x,1.83,.50,c);parts+=obs;bg.append(meta)
    parts+=couplers(pref,half,c)
    man={'role':role,'length_pin_to_pin_m':length,'coupler_pins_m':[[half,0,1],[-half,0,1]],'bogies':bg,'doors':doors,'cargo':'Visual only; independent payload module where present; no mass or loading gameplay'}
    dest=export_modules(kind,parts,man); cam=stage_scene(length);save_scene(dest,kind);render_views(dest,cam,length,['side','three'])
    return dest

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['DayCoach','CompartmentCoach','MailCoach','Boxcar','Flatcar','Gondola']
    for arg in args:
        if arg in ['DayCoach','CompartmentCoach','MailCoach']:passenger(arg)
        elif arg in ['Boxcar','Flatcar','Gondola']:freight(arg)

