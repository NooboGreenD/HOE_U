"""Independent standard-gauge train family, based on the early HOE source design language.
No shared UE models loaded or altered. All runtime pivots recorded at the common rail-top datum.
"""
import sys,math,random,json,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_core import *
from mathutils import Vector

def ringbolts(m,mat,center,rad,axis='x',count=20,small=.025,depth=.014,sign=1):
    x,y,z=center
    for i in range(count):
        q=2*pi*i/count; a,b=rad*cos(q),rad*sin(q)
        if axis=='x':m.rivet(mat,(x,y+a,z+b),(sign,0,0),small,depth)
        elif axis=='y':m.rivet(mat,(x+a,y,z+b),(0,sign,0),small,depth)
        else:m.rivet(mat,(x+a,y+b,z),(0,0,sign),small,depth)

def sidepanel(m,mat,x0,x1,y,z0,z1,windows,th=.07):
    # genuinely open windows, not dark boxes sunk into full wall
    cursor=x0
    for a,b,lo,hi in windows:
        if a>cursor:m.box(mat,((cursor+a)/2,y,(z0+z1)/2),(a-cursor,th,z1-z0))
        if lo>z0:m.box(mat,((a+b)/2,y,(z0+lo)/2),(b-a,th,lo-z0))
        if hi<z1:m.box(mat,((a+b)/2,y,(hi+z1)/2),(b-a,th,z1-hi))
        cursor=b
    if cursor<x1:m.box(mat,((cursor+x1)/2,y,(z0+z1)/2),(x1-cursor,th,z1-z0))
    
def frame_window(m,x0,x1,y,z0,z1,mat='Brass',glass=True,split=False):
    for x in (x0,x1):m.box(mat,(x,y,(z0+z1)/2),(.038,.1,z1-z0+.04))
    for z in (z0,z1):m.box(mat,((x0+x1)/2,y,z),(x1-x0+.04,.10,.045))
    if split:m.box('WoodDark',((x0+x1)/2,y,(z0+z1)/2),(.025,.065,z1-z0))
    if glass:m.box('Glass',((x0+x1)/2,y*.988,(z0+z1)/2),(x1-x0-.035,.022,z1-z0-.04))

def couplers(prefix,end,collection):
    ans=[]
    for s,tag in [(1,'Front'),(-1,'Rear')]:
        pin=s*end; m=Mesh()
        # Separate link socket and pin; exact mating datum at end center z1m.
        m.box('BlackIron',(pin-s*.27,0,1.0),(.44,.34,.23))
        m.box('Steel',(pin-s*.08,0,1.0),(.25,.23,.17))
        m.tube('Steel',(pin,0,1-.16),(pin,0,1+.16),.055,.052,16)
        m.ring('IronOxide',(pin,0,1),0,.085,.02,'z',24)
        m.tube('Steel',(pin-s*.27,-.20,1),(pin-s*.27,.20,1),.065,n=16)
        ans.append(m.obj(f'SM_{prefix}_Coupler_{tag}',(pin,0,1.0),collection))
    return ans

def buffers(m,x,width=1.5,z=1.03):
    s=1 if x>0 else -1
    for y in (-width/2,width/2):
        m.tube('IronOxide',(x-s*.18,y,z),(x+s*.10,y,z),.11,.105,18)
        m.tube('Steel',(x+s*.10,y,z),(x+s*.15,y,z),.145,.145,24)
        m.rivet('BlackIron',(x+s*.153,y,z),(s,0,0),.035,.010,12)

def leafsprings(m,x,y,z,half=.28):
    for k in range(5):
        h=half-k*.035
        coords=[]
        for i in range(8):
            t=-1+2*i/7; coords.append((x+h*t,y,z-k*.032-.08*(1-t*t)))
        for a,b in zip(coords,coords[1:]):m.beam('BlackIron',a,b,.105,.026)
    m.box('Steel',(x,y,z-.065),(.115,.145,.22))
    for end in (-half,half): m.tube('Steel',(x+end,y-.06,z-.015),(x+end,y+.06,z-.015),.045,n=10)

def bogie(prefix,tag,center,distance,r,collection,wagon=True):
    z=r+.42; m=Mesh()
    for s in (-1,1):
        y=s*.43
        m.box('BlackIron',(center,y,z), (distance+.58,.18,.22))
        for dx in (-distance/2,distance/2):
            x=center+dx
            m.box('IronOxide',(x,y,r+.09),(.31,.18,.39)); m.tube('Steel',(x,y-s*.10,r),(x,y+s*.12,r),.115,n=18)
            for bx in (-.11,.11):
                m.rivet('Steel',(x+bx,y+s*.106,r+.21),(0,s,0),.025,.016,8)
            leafsprings(m,x,y,r+.34,.24)
        for dx in (-distance/2-.24,distance/2+.24):
            m.tube('Steel',(center+dx,y-.10,z),(center+dx,y+.10,z),.045,n=14)
    if wagon:
        # External journal boxes, suspension and braces, with plane clearance outside wheel rim.
        # Wheel face <= |Y| .8975; fixed frame min |Y| .9375; axle stub extends into bearing.
        for side in (-1,1):
            yy=side*.99
            m.plate('BlackIron',(center,yy,r+.44),(distance+.64,.105,.18),.045)
            for dx in (-distance*.5,distance*.5):
                x=center+dx
                m.plate('IronOxide',(x,yy,r+.08),(.30,.105,.37),.055)
                m.tube('BlackIron',(x,side*.94,r),(x,side*1.07,r),.115,n=24)
                m.tube('Steel',(x,side*1.07,r),(x,side*1.11,r),.083,.078,24)
                ringbolts(m,'Steel',(x,side*1.114,r),.060,'y',6,.013,.010,side)
                leafsprings(m,x,yy,r+.37,.26)
                for d in (-.22,.22):
                    m.beam('BlackIron',(x+d,yy,r+.45),(x+d*.7,yy,r+.05),.09,.10)
                    m.rivet('Steel',(x+d*.65,side*1.058,r+.27),(0,side,0),.026,.018,8)
            # lower brake hanger/truss ties and bolster
            m.beam('BlackIron',(center-distance*.46,yy,r+.11),(center,yy,r+.04),.095,.075)
            m.beam('BlackIron',(center+distance*.46,yy,r+.11),(center,yy,r+.04),.095,.075)
            m.box('IronOxide',(center,yy,r+.23),(.22,.10,.34))
            m.box('Steel',(center,side*.91,r+.51),(.32,.33,.13))
            m.box('BlackIron',(center,side*.69,r+.58),(.24,.48,.13))
    for dx in (0,-distance*.46,distance*.46):
        m.box('BlackIron',(center+dx,0,z),(.20,1.05,.20))
    m.tube('Steel',(center,0,z+.08),(center,0,z+.23),.21,.17,24)
    ob=m.obj(f'SM_{prefix}_Bogie_{tag}',(center,0,z+.15),collection)
    axs=[]
    for i,dx in enumerate((-distance/2,distance/2)):
        axs.append(wheelset(f'SM_{prefix}_Wheel_{tag}_{i+1}',center+dx,r,r,collection,spokes=9 if not wagon else 0,axle_end=1.04 if wagon else .80))
    return [ob]+axs, {'name':ob.name,'pivot_m':[center,0,z+.15],'wheel_names':[a.name for a in axs],'axle_x_m':[center-distance/2,center+distance/2],'wheel_radius_m':r}

def loco():
    reset(); c=col('10 Standard Locomotive'); pref='StdLoco_232'; parts=[]
    b=Mesh(); # chassis, panels, boiler, cab
    # steel girder frames inside driving wheels; deck and boiler supports
    for y in (-.41,.41):
        b.box('BlackIron',(0,y,1.13),(14.6,.18,.49))
        for x in (-7.15,-3.95,-1.95,.15,2.4,4.7,7.15):b.box('Steel',(x,0,1.18),(.22,1.08,.41))
    for x in (-3,-.9,1.2):
        for s in (-1,1):
            y=s*.44
            b.plate('IronOxide',(x,y,.97),(.50,.20,.63),.045)
            b.tube('Steel',(x,y-s*.115,.82),(x,y+s*.13,.82),.155,.145,24)
            leafsprings(b,x,y,1.39,.38)
            for xx in (x-.18,x+.18):
                for z in (.95,1.18):b.rivet('Steel',(xx,y+s*.108,z),(0,s,0),.031,.016,10)
    for s in (-1,1):
        y=s*1.24
        b.plate('BlackIron',(.33,y,1.78),(11.85,.45,.12),.046)
        b.box('WoodDark',(.33,y,1.859),(11.72,.38,.04))
        b.box('Brass',(.33,s*1.47,1.82),(11.85,.028,.075))
        for x in (-4.65,-3.0,-1.1,.85,2.8,4.65,5.86):
            b.tube('Brass',(x,s*1.4,1.88),(x,s*1.4,2.53),.025,n=12)
            b.tube('Brass',(x,s*1.4,1.88),(x,s*1.4,1.94),.055,n=12)
        b.tube('Brass',(-4.65,s*1.4,2.51),(5.86,s*1.4,2.51),.031,n=14)
        # piston cylinders exactly separate from moving main rod
        b.lathe('IronOxide',(3.72,s*1.03,1.06),[(-.77,.25),(-.70,.31),(.62,.31),(.70,.26),(.70,.19),(-.77,.19)],'x',40)
        b.tube('BlackIron',(2.98,s*1.03,1.06),(4.44,s*1.03,1.06),.25,n=32)
        b.tube('Brass',(2.95,s*1.03,1.06),(2.99,s*1.03,1.06),.285,n=28)
        b.tube('Brass',(4.42,s*1.03,1.06),(4.49,s*1.03,1.06),.285,n=28)
        ringbolts(b,'Steel',(4.49,s*1.03,1.06),.235,'x',12,.027)
        b.box('BlackIron',(2.39,s*1.03,1.06),(1.2,.19,.15))
        b.tube('Steel',(1.83,s*1.03,1.06),(2.99,s*1.03,1.06),.045,n=16)
        b.tube('IronOxide',(2.94,s*.66,1.41),(3.36,s*.66,2.05),.09,n=16)
        # pipe route with elbows and stop fittings
        b.path('Brass',[(-4.34,s*.91,3.34),(-4.05,s*1.005,3.34),(4.75,s*1.005,3.34),(5.04,s*.89,3.16),(5.04,s*.89,2.35)],.038,10)
        b.path('Brass',[(-4.22,s*.82,3.6),(-3.62,s*.99,3.62),(-2.66,s*.99,3.62),(-2.4,s*.99,2.20)],.025,10)
        for x in (-4.13,-2.8,-1.25,.25,1.82,3.40,4.84):
            b.tube('Brass',(x,s*.94,3.34),(x,s*1.03,3.34),.064,n=14)
    # copper painted boiler with top seam and distinct smokebox
    z=2.78
    b.tube('CopperPaint',(-4.54,0,z),(-3.42,0,z),.98,1.015,64)
    b.tube('CopperPaint',(-3.42,0,z),(4.42,0,z),1.015,.98,64)
    b.tube('BlackIron',(4.42,0,z),(5.83,0,z),.998,.99,64)
    b.tube('BlackIron',(5.83,0,z),(6.06,0,z),.99,.91,64)
    b.tube('IronOxide',(6.06,0,z),(6.13,0,z),.91,.86,56)
    b.ring('Steel',(6.14,0,z),0,.83,.038,'x',64)
    b.tube('BlackIron',(6.11,0,z),(6.24,0,z),.80,.75,56)
    b.tube('Brass',(6.24,0,z),(6.29,0,z),.17,.145,24)
    b.tube('Steel',(6.29,0,z),(6.36,0,z),.055,.05,14)
    ringbolts(b,'Steel',(6.145,0,z),.875,'x',28,.023)
    for dz in (-.39,.39):
        b.box('BlackIron',(6.16,.32,z+dz),(.12,.48,.10))
        b.rivet('Brass',(6.235,.47,z+dz),(1,0,0),.04,.024)
    for i,xx in enumerate((-4.34,-3.52,-2.05,-.25,1.52,3.26,4.42,5.56)):
        rr=1.027 if xx<4.42 else 1.007
        b.lathe('Brass' if i<7 else 'IronOxide',(xx,0,z),[(-.044,rr-.015),(-.044,rr),(.044,rr),(.044,rr-.015)],'x',64)
        for j in range(28):
            q=2*pi*j/28; b.rivet('BlackIron' if i<7 else 'Steel',(xx,rr*cos(q),z+rr*sin(q)),(0,cos(q),sin(q)),.022,.013,8)
    for xx in (-2.95,-.65,2.45,3.92):
        b.box('BlackIron',(xx,0,1.94),(.58,1.41,.19))
        for yy in (-.60,.60):b.beam('BlackIron',(xx,yy,1.8),(xx,yy,2.29),.14,.11)
    # stack, steam domes, whistle: original silhouette compressed to ordinary clearance
    b.lathe('BlackIron',(4.88,0,3.74),[(0,.49),(.08,.46),(.15,.31),(.30,.23),(.59,.245),(.68,.35),(.80,.35),(.80,.265),(.64,.225),(.22,.19),(.03,.24)],'z',48)
    b.ring('Brass',(4.88,0,3.74),.655,.305,.02,'z',40)
    for x,r,h in ((-3.23,.38,.55),(-.25,.40,.58),(2.22,.31,.48)):
        a=3.74
        b.lathe('Brass',(x,0,a),[(0,r*1.27),(.045,r*1.27),(.115,r),(h*.68,r),(h*.84,r*.86),(h*.96,r*.52),(h*1.10,.09),(h*1.10,.032),(0,.03)],'z',48)
        b.ring('IronOxide',(x,0,a),.08,r*1.10,.020,'z',36)
        b.ring('Brass',(x,0,a),h*.70,r,.025,'z',36)
        ringbolts(b,'BlackIron',(x,0,a+.085),r*1.21,'z',12,.018,.012)
        b.tube('Brass',(x,0,a+h),(x,0,a+h+.085),.075,.054,16)
    for y,h in ((-.17,.35),(0,.48),(.17,.38)):
        b.tube('Brass',(-3.76,y,3.76),(-3.76,y,3.76+h),.044,.041,16)
        b.lathe('Brass',(-3.76,y,3.76+h),[(0,.04),(.05,.085),(.10,.09),(.16,.045),(.10,.018),(0,.018)],'z',20)
    # square brass headlight and two rear markers
    b.plate('BlackIron',(5.72,0,3.83),(.48,.52,.11),.04)
    b.plate('Brass',(5.76,0,4.132),(.40,.47,.54),.05)
    b.tube('BlackIron',(5.94,0,4.13),(6.10,0,4.13),.245,.23,36)
    b.ring('Brass',(6.11,0,4.13),0,.205,.035,'x',36)
    b.tube('Lamp',(6.105,0,4.13),(6.111,0,4.13),.179,n=32)
    b.tube('Brass',(5.76,0,4.38),(5.76,0,4.50),.15,.036,16)
    # pilot (light open 13 bars) and buffer beam
    b.plate('IronOxide',(7.32,0,1.00),(.45,2.78,.31),.04); buffers(b,7.52,1.82,1.03)
    b.plate('BlackIron',(-7.79,0,1.00),(.35,2.78,.30),.04);buffers(b,-7.97,1.82,1.03)
    for y in (-1.20,-.9,-.60,-.30,0,.30,.60,.90,1.20):
        front=8.05-abs(y)*.075
        b.beam('Brass',(7.53,y,1.00),(front,y,.19),.075,.095)
    b.beam('BlackIron',(7.93,-1.24,.19),(7.93,1.24,.19),.09,.10)
    # Cab: open rear vestibule and genuine 0.93m entry gap each side; separate gate hinges
    fl=1.50; ywall=1.37
    b.plate('BlackIron',(-6.19,0,1.423),(3.52,2.87,.154),.05)
    for i in range(17):
        b.box('Wood',(-7.83+i*.205,0,1.519),(.197,2.76,.038))
    for s in (-1,1):
        y=s*ywall
        # side panel x−6.53..−4.46 with two glazed window openings
        windows=[(-6.43,-5.62,2.50,3.54),(-5.46,-4.59,2.50,3.54)]
        sidepanel(b,'Wood',-6.57,-4.45,y,1.55,3.91,windows,.12)
        for a,bb,lo,hi in windows:
            frame_window(b,a,bb,s*1.437,lo,hi,glass=True,split=True)
            b.box('WoodDark',((a+bb)/2,s*1.438,2.00),(bb-a-.11,.044,.77))
            for z0 in (1.66,2.35):b.box('Brass',((a+bb)/2,s*1.463,z0),(bb-a-.11,.02,.025))
            for xx in (a+.06,bb-.06):b.box('Brass',(xx,s*1.463,2.01),(.027,.02,.71))
        for x in (-7.74,-6.57,-4.45):
            b.box('WoodDark',(x,y,2.75),(.16,.18,2.40))
            for zz in (1.72,2.15,3.75):b.rivet('Brass',(x,s*1.47,zz),(0,s,0),.032,.015)
        # safe stairs, entry at x -7.52..−6.67, just under cab floor
        for k in range(4):
            zz=1.45-k*.34
            yy=s*(1.346+k*.044)
            b.box('BlackIron',(-7.15,yy,zz),(.95,.235,.06))
            for xx in (-7.59,-6.71):b.beam('BlackIron',(xx,s*1.35,1.40),(xx,s*1.48,.41),.055,.035)
            for xx in (-7.49,-6.82):b.rivet('Steel',(xx,yy,zz+.032),(0,0,1),.023)
        # grab rails sit outside the clear doorway
        for x in (-7.68,-6.62):b.tube('Brass',(x,s*1.474,1.02),(x,s*1.474,3.02),.029,n=14)
        for x in (-7.79,-7.52):
            b.tube('Brass',(x,s*1.35,1.53),(x,s*1.35,2.47),.028,n=12)
        # rear low protection, clear center
        b.box('WoodDark',(-7.84,s*.99,1.96),(.09,.71,.83))
        b.tube('Brass',(-7.84,s*.63,2.39),(-7.84,s*1.39,2.39),.029,n=12)
        # red marker at rear exterior
        b.plate('Brass',(-7.89,s*1.18,2.18),(.19,.22,.35),.025)
        b.tube('RedLamp',(-8.001,s*1.18,2.19),(-8.015,s*1.18,2.19),.088,n=24)
    # cab front around boiler opening, windows and arch
    for s in (-1,1):
        # wall strips around true front window beside boiler
        b.box('WoodDark',(-4.48,s*1.25,2.72),(.13,.25,2.31))
        b.box('Wood',(-4.49,s*.98,3.68),(.12,.58,.47))
        b.box('Wood',(-4.49,s*1.0,2.07),(.12,.65,1.03))
        for yy in (s*.79,s*1.17):b.box('Brass',(-4.57,yy,2.99),(.05,.029,1.0))
        for zz in (2.50,3.51):b.box('Brass',(-4.57,s*.98,zz),(.05,.40,.037))
        b.box('Glass',(-4.51,s*.98,3.00),(.025,.37,.98))
    b.box('Wood',(-4.47,0,3.84),(.13,2.70,.26))
    # cab roof curved with separate seam bands
    b.roof('BlackIron',-8.06,-4.28,1.52,3.93,.36,.065,40)
    for xx in (-7.97,-7.1,-6.0,-4.36):
        coords=[(xx,1.525*cos(q*pi/25),3.955+.36*sin(q*pi/25)) for q in range(26)]
        b.path('IronOxide',coords,.027,8)
        for k in range(0,26,2):
            a=k*pi/25;b.rivet('Steel',(xx,1.525*cos(a),3.955+.36*sin(a)),(0,cos(a),sin(a)),.015,.009,8)
    # rear cab backhead, working gauges and controls accessible from open cab
    b.tube('BlackIron',(-4.64,0,2.72),(-4.53,0,2.72),.97,.97,48)
    b.ring('Brass',(-4.66,0,2.72),0,.88,.033,'x',44)
    ringbolts(b,'Brass',(-4.664,0,2.72),.87,'x',20,.022,.014,-1)
    b.plate('IronOxide',(-4.72,0,2.00),(.17,.64,.55),.05)
    b.plate('BlackIron',(-4.83,0,2.04),(.05,.46,.39),.035)
    b.box('VeinIndicator',(-4.865,0,2.13),(.008,.20,.10)) # restrained removable local visual
    for yy,zz,rr in [(-.59,3.14,.14),(-.28,3.35,.17),(0,3.42,.16),(.30,3.35,.17),(.61,3.11,.13)]:
        b.tube('BlackIron',(-4.69,yy,zz),(-4.82,yy,zz),rr,n=24)
        b.ring('Brass',(-4.83,yy,zz),0,rr-.014,.019,'x',24)
        b.tube('GaugePaper',(-4.833,yy,zz),(-4.838,yy,zz),rr-.036,n=24)
        b.beam('BlackIron',(-4.84,yy,zz),(-4.84,yy+rr*.50,zz+rr*.30),.015,.012)
        for i in range(10):
            q=i*pi*1.5/9-pi/4;b.rivet('BlackIron',(-4.84,yy+(rr-.043)*cos(q),zz+(rr-.043)*sin(q)),(-1,0,0),.009,.005,6)
    for s in (-1,1):
        b.path('Brass',[(-4.78,s*.54,3.00),(-4.91,s*.83,2.82),(-4.91,s*.83,1.68)],.023,10)
        b.tube('Brass',(-5.18,s*1.1,1.57),(-5.18,s*1.1,2.18),.055,n=16)
        b.tube('Brass',(-5.18,s*1.1,2.18),(-5.08,s*.99,2.34),.037,n=14)
        b.tube('WoodDark',(-5.13,s*.99,2.34),(-5.02,s*.99,2.34),.061,n=16)
    # driver's seat pilot (human-size; floor clear 0.90m corridor)
    b.tube('BlackIron',(-5.31,-.82,1.55),(-5.31,-.82,1.98),.085,n=18)
    b.plate('Leather',(-5.31,-.82,2.06),(.50,.49,.15),.065)
    b.plate('Leather',(-5.58,-.82,2.34),(.12,.49,.53),.05)
    b.beam('Brass',(-5.55,-1.055,2.14),(-5.55,-1.055,2.55),.025,.025)
    b.beam('Brass',(-5.55,-.56,2.14),(-5.55,-.56,2.55),.025,.025)
    # handholds, rear toolbox, lubricator and copper lines along body
    for yy in (-1.02,1.02):
        b.box('IronOxide',(-4.96,yy,1.75),(.65,.39,.33))
        b.box('Brass',(-4.96,yy,1.93),(.68,.40,.045))
    # Continuous drawgear support from end beams through pilot, with transmission to longitudinal frame.
    for sign,inner,tip in [(1,7.23,8.05),(-1,-7.60,-8.07)]:
        b.box('BlackIron',((inner+tip)/2,0,.98),(abs(tip-inner),.38,.32))
        b.plate('IronOxide',(tip,0,.98),(.18,.48,.30),.04)
        for side in (-1,1):
            b.beam('BlackIron',(inner,side*.75,1.08),(tip,side*.22,1.00),.13,.14)
        for yy in (-.14,.14):b.rivet('Steel',(tip,yy,1.15),(0,0,1),.027,.013,8)
    # Piston slide guides and crosshead, visibly tied into the frame.
    for side in (-1,1):
        yy=side*1.03
        for zz in (.92,1.20):
            b.beam('Steel',(2.18,yy,zz),(2.99,yy,zz),.11,.075)
        b.plate('IronOxide',(2.88,yy,1.06),(.28,.28,.26),.035)
        for dx in (-.089,.089):b.rivet('Steel',(2.88+dx,yy+side*.151,1.06),(0,side,0),.026,.018,10)
        for xx in (-3,-.9,1.2):
            b.beam('IronOxide',(xx+.28,side*.48,1.34),(xx+.28,side*.48,.86),.10,.10)
            b.beam('IronOxide',(xx-.28,side*.48,1.34),(xx-.28,side*.48,.86),.10,.10)
    # Full step carrier/edge lips: 0.85 m clear passage behind handrail posts remains.
    for side in (-1,1):
        for xx in (-7.58,-6.72):
            b.beam('BlackIron',(xx,side*1.29,1.46),(xx,side*1.49,.38),.075,.075)
        for k in range(4):
            zz=1.45-k*.34; yy=side*(1.346+k*.044)
            b.box('Steel',(-7.15,yy+side*.105,zz+.034),(.93,.018,.02))
            for i in range(8):
                x=-7.55+i*.114;b.box('IronOxide',(x,yy,zz+.037),(.022,.14,.012))
    body=b.obj(f'SM_{pref}_Body',(0,0,0),c); parts.append(body)
    # hinged half-gates, default open geometry build with gate along rear wall, preserving entry
    doors=[]
    for s,tag in [(-1,'Left'),(1,'Right')]:
        x=-7.65;y=s*1.375; m=Mesh()
        # gate is open 90°: extends inward along Y at rear; pivot vertical
        m.box('WoodDark',(x,y-s*.39,1.94),(.075,.78,.70))
        for zz in (1.62,2.25):m.box('Brass',(x+.045,y-s*.39,zz),(.028,.80,.034))
        for yy in (y-s*.76,y-s*.04):m.box('Brass',(x+.045,yy,1.94),(.028,.034,.64))
        m.tube('Steel',(x,y,1.60),(x,y,2.30),.045,n=16)
        ob=m.obj(f'SM_{pref}_EntryGate_{tag}',(x,y,1.50),c); parts.append(ob);doors.append({'part':ob.name,'hinge_axis':'Z','default':'open','close_delta_deg':90*s,'entry_clear_m':.98})
    wheels=[]; axleXs=[-3.0,-.9,1.2]; r=.82; crank=.24
    for i,x in enumerate(axleXs,1):
        ob=wheelset(f'SM_{pref}_Driver_{i}',x,r,r,c,spokes=14,crank=crank); parts.append(ob);wheels.append({'part':ob.name,'center_m':[x,0,r],'radius_m':r,'crank_m':crank})
    bgs=[]
    for tag,cx,base in [('Front',5.35,1.9),('Rear',-5.7,1.4)]:
        o,desc=bogie(pref,tag,cx,base,.48,c,wagon=False); parts+=o;bgs.append(desc)
    rods=[]
    for s,tag in [(-1,'Left'),(1,'Right')]:
        y=s*(.7525+.255); px=(-3+crank if s<0 else -3);pz=(r if s<0 else r+crank)
        m=Mesh();m.beam('Steel',(px,y,pz),(px+4.2,y,pz),.10,.095)
        for xx in (px,px+2.10,px+4.20):
            m.tube('Steel',(xx,y-.067,pz),(xx,y+.067,pz),.142,.142,26)
            m.tube('IronOxide',(xx,y-s*.079,pz),(xx,y+s*.079,pz),.087,.087,20)
            m.tube('Brass',(xx,y+s*.069,pz),(xx,y+s*.088,pz),.095,n=20)
        ob=m.obj(f'SM_{pref}_Rod_{tag}',(px,y,pz),c);parts.append(ob);rods.append({'part':ob.name,'pin_base_m':[px,y,pz],'span_m':4.2,'drives':['Driver_1','Driver_2','Driver_3'],'kinematics':'same angle all axles, translation follows first crank; left/right quartered 90°'})
        # main rod rotates about third driver pin, end to cylinder guide
        a=(px+4.2,y,pz); forward=(2.91,y,1.06)
        m=Mesh();m.beam('Steel',a,forward,.09,.13)
        m.tube('Steel',(a[0],y-.066,a[2]),(a[0],y+.066,a[2]),.122,n=24)
        m.tube('Brass',(forward[0],y-.060,forward[2]),(forward[0],y+.060,forward[2]),.087,n=20)
        ob=m.obj(f'SM_{pref}_ConnectingRod_{tag}',a,c);parts.append(ob);rods.append({'part':ob.name,'pin_base_m':list(a),'idle_crosshead_m':list(forward),'kinematics':'rotate about driver pin, slider target along X; rig in engine'})
    parts+=couplers(pref,8.4,c)
    man={'role':'Locomotive 2-3-2 inspired by preserved early HOE prototype; separate new model',
        'length_pin_to_pin_m':16.8,'coupler_pins_m':[[8.4,0,1],[-8.4,0,1]],
        'vehicle_length_body_m':16.16,'nominal_width_m':3.04,'nominal_height_m':4.55,
        'driving_axles':wheels,'bogies':bgs,'rods':rods,'doors':doors,
        'cab':{'floor_top_z_m':1.538,'entry_x_interval_m':[-7.51,-6.66],'open_width_m':.85,'standing_clear_height_m':2.35,'standing_clear_width_m':.92,'driver_seat_center_m':[-5.31,-.82,2.125],'driver_pose_capsule_center_m':[-5.23,-.82,2.62],'driver_forward':'+X','entry_position_m':[-7.08,-1.86,.90],'notes':'70×180 standing clearance planned in open entry, seated animation not built; mesh static until integration'},
        'source_visual':'Read-only tools/ue-editor/build_kit_meshes.py: locomotive(); docs/assets/train/train-09-locomotive-side.jpg. No original mesh exported or touched.'}
    dest=export_modules('Locomotive_232',parts,man)
    cam=stage_scene(16.8); save_scene(dest,'Locomotive_232'); render_views(dest,cam,16.8,['side','three','front','top','cab','detail'])
    return dest

def tender():
    reset(); c=col('10 Standard Tender'); pref='StdTender'; parts=[]; b=Mesh()
    length=8.0; end=4.0
    for y in (-.43,.43):b.box('BlackIron',(0,y,1.06),(7.32,.19,.34))
    b.plate('BlackIron',(0,0,1.28),(7.54,2.86,.18),.06)
    for x in (-3.63,3.63):
        b.plate('IronOxide',(x,0,1.00),(.30,2.76,.31),.04);buffers(b,x+(.10 if x>0 else -.10),1.82)
    # water tank, coal bunker dark black-painted iron; exposed wood stave trim
    b.plate('CopperPaint',(0,0,2.21),(6.70,2.82,1.69),.15)
    b.plate('BlackIron',(0,0,3.087),(6.77,2.88,.085),.1)
    b.box('BlackIron',(0,-.015,3.12),(5.3,1.74,.06))
    # coal bunker above black top, rear water cap
    for s in (-1,1):
        y=s*1.30;b.box('IronOxide',(.45,y,3.31),(4.85,.12,.43))
        b.box('Brass',(.45,y,3.545),(4.85,.145,.038))
        b.box('BlackIron',(0,s*1.41,1.51),(6.70,.09,.17))
        for x in (-3.15,-1.64,0,1.64,3.15):
            b.box('Brass',(x,s*1.421,2.185),(.055,.025,1.5))
            for z in (1.58,2.1,2.62,2.93):b.rivet('BlackIron',(x,s*1.44,z),(0,s,0),.023,.014)
        for x in (-3.22,3.22):
            for k in range(4):b.box('BlackIron',(x,s*1.45,.52+k*.25),(.44,.24,.055))
            b.tube('Brass',(x-.24,s*1.449,.53),(x-.24,s*1.449,3.20),.026,n=12)
        # end small lamps / drain
        b.tube('Brass',(-2.61,s*1.2,1.36),(-2.61,s*1.46,1.36),.065,n=14);b.tube('IronOxide',(-2.61,s*1.46,1.36),(-2.61,s*1.46,1.18),.064,n=14)
    for x in (-2.06,2.88):
        b.box('IronOxide',(x,0,3.27),(.13,2.76,.31))
    rng=random.Random(479)
    def coalheight(x,y):return 3.153+.225*(1-(abs(y)/1.20)**2)+.026*sin(x*2.7)+.018*cos(x*5.7+y*4)
    nx,ny=42,18; verts=[]
    for i in range(nx+1):
        for j in range(ny+1):
            x=-1.98+i*4.77/nx;y=-1.18+j*2.36/ny
            verts.append((x,y,coalheight(x,y)+rng.uniform(-.026,.025)))
    fs=[]
    for i in range(nx):
        for j in range(ny):
            k=i*(ny+1)+j;fs.extend([(k,k+ny+1,k+1),(k+1,k+ny+1,k+ny+2)])
    b.add(verts,fs,'Coal')
    for _ in range(510):
        x=rng.uniform(-1.93,2.75);y=rng.uniform(-1.13,1.13);z=coalheight(x,y)+rng.uniform(.002,.040)
        m=.066+rng.random()*.083
        vs=[(x+m*cos(i*pi/4)*rng.uniform(.68,1.2),y+m*sin(i*pi/4)*rng.uniform(.68,1.2),z+rng.uniform(-.05,.05)) for i in range(8)]
        vs.extend([(x,y,z-.067),(x+.014,y-.02,z+.065)])
        b.add(vs,[(i,(i+1)%8,9) for i in range(8)]+[((i+1)%8,i,8) for i in range(8)],'Coal')
    b.tube('Brass',(-2.65,0,3.12),(-2.65,0,3.23),.34,.31,28); b.ring('BlackIron',(-2.65,0,3.22),0,.25,.033,'z',28)
    # handbrake stand and grab rails
    b.tube('BlackIron',(-3.37,.94,1.43),(-3.37,.94,2.10),.075,n=18)
    b.ring('Brass',(-3.37,.94,2.15),0,.21,.025,'z',28)
    for x in (-3.6,3.6):
        for s in (-1,1):
            y=s*1.18;b.tube('Brass',(x,y,1.43),(x,y,2.42),.023,n=12)
        b.tube('Brass',(x,-1.18,2.42),(x,1.18,2.42),.026,n=12)
    parts.append(b.obj(f'SM_{pref}_Body',(0,0,0),c)); bog=[]
    for tag,x in [('Front',2.45),('Rear',-2.45)]:
        obs,meta=bogie(pref,tag,x,1.55,.50,c);parts+=obs;bog.append(meta)
    parts+=couplers(pref,end,c)
    man={'role':'Standard tender coal/water','length_pin_to_pin_m':8,'coupler_pins_m':[[4,0,1],[-4,0,1]],'bogies':bog,'capacity':'visual only; no mass simulation'}
    dest=export_modules('Tender',parts,man); cam=stage_scene(length); save_scene(dest,'Tender');render_views(dest,cam,length,['side','three','top'])
    return dest

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['locomotive','tender']
    for arg in args:
        if arg=='locomotive':loco()
        elif arg=='tender':tender()
