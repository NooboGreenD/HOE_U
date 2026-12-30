"""Local metres. Flow is +X. Tailwater is elevation zero."""
from w06_cliffkit import *
def wheel():
    m=Mesh(640)
    R=2.79
    def p(i,y,r):return r*cos(i*pi/16),y,r*sin(i*pi/16)
    for y in [-1,1]:
        for j in range(32):
            for r in [2.41,2.77]:
                stick(m,'WaterOak',p(j,y,r),p(j+1,y,r),.178,.16)
            stick(m,'iron',p(j,y*1.092,2.69),p(j+1,y*1.092,2.69),.065,.124)
            if j%4==0:
                stick(m,'PortShipwood',p(j,y,.13),p(j,y,2.72),.185,.184)
                stick(m,'PortTarOak',p(j,y,1.51),p(j+2,y,2.41),.117)
        line(m,'PortTarOak',(0,y-.18,0),(0,y+.18,0),.548,n=16)
        line(m,'iron',(0,y-.21,0),(0,y+.21,0),.376,n=14)
    for j in range(32):
        stick(m,'SplitAlder',p(j,-1,2.56),p(j,1,2.56),.27,.15)
        facet(m,'PortShipwood',[p(j,-1,2.36),p(j,1,2.36),p(j+.63,1,R+.155),p(j+.63,-1,R+.155)],p(j+1,0,2.4))
        facet(m,'WaterOak',[p(j,-1,2.36),p(j,1,2.36),p(j+.63,1,R+.155),p(j+.63,-1,R+.155)],p(j-1,0,2.4))
    line(m,'WaterOak',(0,-7.42,0),(0,2.69,0),.253,n=14)
    for i in range(24):
        stick(m,'WaterOak',p(i*4/3,-6.8,1.14),p((i+1)*4/3,-6.8,1.14),.286)
        stick(m,'SplitAlder',p(i*4/3,-6.83,.98),p(i*4/3,-6.83,1.42),.143)
        if i%4==0:stick(m,'SmokeLarch',p(i*4/3,-6.8,.1),p(i*4/3,-6.8,1.11),.142)
    return m
def millstone():
    m=Mesh(940)
    line(m,'Marl',(0,0,-.17),(0,0,.146),1.187,n=32)
    line(m,'PortPewter',(0,0,.145),(0,0,.17),1.152,n=32)
    line(m,'iron',(0,0,.167),(0,0,.24),.354,n=14)
    line(m,'WaterOak',(0,0,.18),(0,0,.674),.105)
    for j in range(16):
        t=j*pi/8
        stick(m,'Reef',(.286*cos(t),.286*sin(t),.166),(1.105*cos(t+.212),1.105*sin(t+.212),.166),.037,.018)
    return m
def lock(idx,h):
    m=Mesh(6423+idx);q=m.rng
    # Segmented stone sill, broad overflow lip and separate timber sluice.
    box(m,'Reef',(-.81,0,(h-3.98)/2),(3.1,65.,h+3.86))
    for j in range(-32,33):
        x=.782
        for k in range(7):
            box(m,q.choice(stone),(x,j,h-.396-.73*k),(.54,1.017,.732))
        box(m,'Marl',(-.79,j,h-.092),(3.68,1.025,.146))
    for y in [-29,-22,-15,-11.72,-8.19,-3.6,2.7,9.,15.3,21.6,28]:
        box(m,'PortDampStone',(-.42,y,h*.5-1.09),(4.1,.94,h+4.4))
        box(m,'PortPewter',(-.34,y,h+1.062),(4.49,1.221,.367))
        for x in [-2.156,1.33]:
            box(m,'WaterOak',(x,y,h+.12),(.42,1.08,4.36))
            box(m,'iron',(x,y,h+2.14),(.48,1.17,.179))
    for j in range(-103,104):
        box(m,q.choice(['WaterOak','SmokeLarch','SplitAlder']),(-1.32,j*.327,h+1.39),(2.34,.329,.185))
        if j%5==0:
            for x in [-2.33,-.28]:
                box(m,'Pitch',(x,j*.327,h+1.91),(.145,.147,1.21))
    for x in [-2.33,-.28]:
        for z in [1.84,2.414]:box(m,'SmokeLarch',(x,0,h+z),(.167,67.59,.138))
    for y in [-25,-12,1,14,27]:
        box(m,'WaterOak',(-2.27,y,h+2.52),(.241,.24,2.64))
        line(m,'PortGlow1',(-2.27,y,h+3.72),(-2.27,y,h+4.14),.186,n=8)
        line(m,'PortGreenCopper',(-2.27,y,h+4.14),(-2.27,y,h+4.41),.352,.04,n=8)
    for x in [2.67,5.04,7.44]:
        for y in [-7.87,-12.23]:
            box(m,'PortTarOak',(x,y,-.235),(.575,.543,5.432))
            stick(m,'WaterOak',(x,y,.27),(5.04,y,2.41),.29)
            box(m,'iron',(x,y,2.41),(.637,.57,.177))
    for y in [-7.87,-12.23]:
        box(m,'WaterOak',(5.04,y,2.107),(5.86,.492,.358))
        box(m,'iron',(5.04,y,2.44),(.909,.669,.51))
    # Mill foundation, open wheel bay, grain store and accessible raised milling floor.
    box(m,'PortDampStone',(9.7,-19.58,-.61),(12.47,12.41,5.177))
    box(m,'Pitch',(9.71,-19.58,2.08),(12.54,12.62,.224))
    for j in range(44):
        x=3.63+j*.284
        box(m,q.choice(['WaterOak','SplitAlder','PortShipwood']),(x,-19.576,2.262),(.285,12.671,.151))
        if abs(x-9.71)>1.65:box(m,'PortLimewash',(x,-25.72,4.786),(.294,.24,5.06))
        if abs(x-9.71)>2.18:box(m,'PortDun',(x,-13.48,6.41),(.301,.233,1.656))
    for x in [3.58,6.754,9.713,12.793,15.872]:
        for y in [-25.67,-13.47]:
            if abs(x-9.713)>.05:box(m,'Pitch',(x,y,4.66),(.351,.401,5.195))
            for s in [-1,1]:stick(m,'SmokeLarch',(x,y,5.65),(x+1.26*s,y,7.056),.225)
    for s in [-1,1]:
        x=9.73+6.14*s
        box(m,'PortTarOak',(9.73,-19.57+6.17*s,7.092),(13.16,.41,.42))
        for j in range(38):
            y=(j-18.5)*.331-19.57
            z=11.46-.684*abs(y+19.57)
            bottom=5.8 if s>0 and abs(y+19.57)<1.531 else 2.26
            box(m,q.choice(['SmokeLarch','PortShipwood','WaterOak']),(x,y,(z+bottom)*.5),(.26,.339,z-bottom))
        box(m,'PortTarOak',(x,-19.57,7.),(.48,12.86,.395))
        for i in [-2,2]:
            y=-19.57+i*1.915
            box(m,'Pitch',(x+.16*s,y,4.58),(.174,1.49,1.73))
            box(m,'PortGlow0',(x+.255*s,y,4.6),(.07,1.23,1.49))
            for a in [-1,0,1]:box(m,'Pitch',(x+.305*s,y+.5*a,4.59),(.078,.095,1.642))
        for j in range(45):
            x=2.602+j*.324
            for i in range(7):
                a=i*1.076;b=a+1.141
                stick(m,q.choice(['LichenTiles','SmokeLarch','WaxShakes'] if idx==0 else ['PortFired','WaxShakes','PortUmber']),(x,-19.57+s*a,11.798-a*.68),(x,-19.57+s*b,11.905-b*.68),.329,.156)
    for j in range(9):box(m,'Marl',(16.14+j*.348,-19.57,2.029-j*.17),(.392,3.54,.431))
    box(m,'Pitch',(9.73,-19.57,11.88),(14.91,.533,.467))
    for dy in [-1,1]:
        box(m,'Pitch',(9.6,-17.39+dy*1.42,3.486),(.195,.22,2.37))
        box(m,'SmokeLarch',(9.6,-17.39+dy*1.42,4.595),(3.49,.222,.229))
    line(m,'WaterOak',(9.6,-17.39,2.342),(9.6,-17.39,2.88),1.389,n=18)
    line(m,'Marl',(9.6,-17.39,2.873),(9.6,-17.39,3.113),1.18,n=32)
    line(m,'SplitAlder',(9.6,-17.39,4.274),(9.6,-17.39,5.671),.243,1.045,n=8)
    for i in range(6):
        x=6.01+i*1.292
        line(m,'Sailcloth',(x,-23.48,2.331),(x,-23.48,3.192),.471,.49,9)
        line(m,'Sailcloth',(x,-23.48,3.192),(x,-23.48,3.471),.49,.13,9)
    return m

