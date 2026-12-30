"""West harbour cart arch. Local metres, travel from -Y towards town."""
from w06_cliffkit import *
def vault(m,x,y,z,lo,hi,r=5.04,mat='PortDampStone',outer=None):
    # Barrel vault with tapered voussoirs. Joints stay radial.
    for j in range(24):
        a,b=pi*j/24,pi*(j+1)/24
        mid=.5*(a+b)
        def p(t,i,g):return x+cos(t)*i,y+g,z+sin(t)*i
        k=mat if mat else m.rng.choice(['CapeGris','PortDampStone','PortGalena','PortPewter','Reef'])
        if outer:
            L=[p(a,r,lo),p(b,r,lo),p(b,outer,lo),p(a,outer,lo)]
            H=[at(v,y=hi-lo)for v in L]
            inside=p(mid,(r+outer)*.5,(hi+lo)*.5)
            for i in range(4):facet(m,k,[L[i-1],L[i],H[i],H[i-1]],inside)
            facet(m,k,L,inside);facet(m,k,H,inside)
        else:
            facet(m,k,[p(a,r,lo),p(b,r,lo),p(b,r,hi),p(a,r,hi)],p(mid,r+1,0))
def sconce(m,x,y,z,side):
    p=(x,y,z)
    stick(m,'iron',at(p,x=side*.51,z=-.38),p,.081)
    stick(m,'iron',at(p,x=side*.51),p,.082)
    line(m,'PortGlow1',p,at(p,z=.56),.144,.128,n=8)
    for j in range(4):
        b=at(p,x=cos(j*pi/2)*.154,y=sin(j*pi/2)*.154)
        line(m,'iron',b,at(b,z=.57),.019,n=5)
    line(m,'gold',at(p,z=-.07),p,.193,.18,n=8)
    line(m,'PortGreenCopper',at(p,z=.56),at(p,z=.84),.245,.04,n=8)
def masons(axis,wings):
    m=Mesh(60390);q=m.rng
    def floor(y):return min(axis,key=lambda p:abs(p[1]-y))[2]
    for j in range(53):
        y=-52+j*2
        a=floor(y);b=floor(y+2)
        vault(m,-13,y,a+2.286,-.017,2.018,5.17,'PortDampStone' if j%4 else 'CapeGris')
        for s in (-1,1):
            box(m,'CapeGris',(-13+s*5.49,y+1,a+.941),(.72,2.012,2.896))
            box(m,'PortGalena',(-13+s*5.05,y+1,a+.261),(.54,2.017,.61))
            for z in [2.26,2.43]:
                box(m,'Reef',(-13+s*5.13,y+1,a+z),(.338,2.018,.182))
            if j%4==0:
                for k in range(5):chip(m,q.choice(stone),(-13+s*5.038,y,a+.257+k*.481),(.486,.771,.493),0,.074)
        if j%4==0:vault(m,-13,y,a+2.286,-.318,.318,4.809,None,5.311)
    # Bronze service pipes on brackets with flanged couplings.
    for s in (-1,1):
        for slot in (0,1):
            x=-13+s*(4.48-.286*slot)
            for j in range(13):
                a=-51+j*8;b=8+a;z=3.1+slot*.428;r=.129-slot*.048
                line(m,'PortGreenCopper',(x,a,floor(a)+z),(x,b+.06,floor(b)+z),r,n=12)
                line(m,'gold',(x,a-.043,floor(a)+z),(x,a+.144,floor(a)+z),r+.064,n=12)
                if slot==0:stick(m,'iron',(x,a,floor(a)+z),(-13+s*5.13,a,floor(a)+z-.48),.116)
        for y in range(-47,51,14):sconce(m,-13+s*4.565,y,floor(y)+2.57,s)
    for y,normal in [(-52,-1),(54,1)]:
        z=floor(y);cap=14.75 if normal>0 else 13.41
        for s in (-1,1):
            # Spandrels above the opening are solid to the earth cut.
            for j in range(29):
                x=(j+.5)*.212
                low=2.27+sqrt(max(0,5.09**2-x*x)) if x<5.09 else -.61
                box(m,'PortDampStone',(-13+s*x,y,z+(low+cap)*.5),(.218,1.31,cap-low))
            for j in range(19):
                low,high=j*.659,(j+1)*.659
                w=sqrt(max(0,5.06**2-max(0,low-2.27)**2))
                n=ceil((7.4-w)/1.62)
                for i in range(n):
                    l=(7.4-w)/n
                    chip(m,q.choice(['CapeGris','PortPewter','Reef','PortDampStone']),(-13+s*(w+(i+.5)*l),y+normal*.675,z+low+.334),(l+.046,.55,.69),0,.076)
            for j in range(17):
                chip(m,q.choice(['CapeGris','Reef','CapeMarl']),(-13+s*6.79,y+normal*1.04,z+.398+j*.798),(1.618,1.942,.82))
            for h in [.56,2.36,8.52,12.76,13.33]:
                box(m,'PortGalena',(-13+s*6.79,y+normal*1.04,z+h),(1.95,2.18,.34))
            for j in range(4):
                chip(m,'CapeMarl',(-13+s*5.45,y+normal*1.111,z+.285+j*.571),(1.09,.912,.581))
            sconce(m,-13+s*5.99,y+normal*1.99,z+3.121,s)
            # Iron finial above a battered pier, with brass shoes.
            p=(-13+s*6.79,y+normal*1.14,z+13.46)
            line(m,'gold',p,at(p,z=.34),.592,.462)
            line(m,'PortGreenCopper',at(p,z=.34),at(p,z=1.84),.644,.048,8)
        vault(m,-13,y+normal*.859,z+2.276,-.69,.69,4.862,None,5.9)
        box(m,'PortGalena',(-13,y+normal*.37,z+12.64),(15.46,1.61,.39))
        box(m,'CapeGris',(-13,y,z+(12.69+cap)*.5),(13.1,1.29,cap-12.65))
        # Keystone and a castellated crest above the arch.
        chip(m,'CapeMarl',(-13,y+normal*1.07,z+7.86),(1.25,1.582,1.641))
        for j in range(-4,5):
            box(m,'Reef',(-13+j*1.349,y+normal*.52,z+cap-.064),(1.37,1.49,.486))
        for r,d,k in [(1.372,.19,'gold'),(1.235,.285,'PortGreenCopper'),(.678,.355,'gold')]:
            line(m,k,(-13,y+normal*.952,z+10.31),(-13,y+normal*(.952+d),z+10.31),r,n=28)
        for j in range(12):
            a=pi*j/6
            stick(m,'gold',(-13+.74*cos(a),y+normal*1.27,z+10.31+.74*sin(a)),(-13+1.116*cos(a),y+normal*1.27,z+10.31+1.116*sin(a)),.084)
    for row in wings:
        for i,((x,y,h),(_,y1,h1)) in enumerate(zip(row,row[1:])):
            s=1 if x>-13 else -1
            base=floor(y)
            head=max(h,h1)
            if head<base-.24:continue
            u0=x-s*.16
            box(m,'PortDampStone',(u0,y+.5,(head-41.36)*.5),(1.03,1.026,head+41.66))
            stick(m,'CapeGris',(u0,y-.028,h+.43),(u0,y1+.025,h1+.43),1.288,.314)
            if i%5==1:
                box(m,'Reef',(x-s*.508,y+.5,(head+base-.32)*.5),(.946,1.038,head-base+1.13))
                chip(m,'PortPewter',(x-s*.508,y+.5,head+.539),(1.354,1.273,.512))
    return m

def approach(axis):
    m=Mesh(60391);q=m.rng
    last=[]
    for i,(x,y,z)in enumerate(axis):
        a,b,_=axis[max(0,i-1)]
        c,d,_=axis[min(len(axis)-1,i+1)]
        ph=atan2(d-b,c-a)
        edge=4.194 if y<-91 else 4.037
        def P(v,w=0):return x-v*sin(ph),y+v*cos(ph),z+w
        row=[P(-edge,-3.59),P(-edge,-.051),P(-3.43,-.056),P(-2.87,-.044),P(-1.78,-.023),P(-1.23,-.047),P(0,-.013),P(1.23,-.047),P(1.78,-.023),P(2.87,-.044),P(3.43,-.056),P(edge,-.051),P(edge,-3.59)]
        if last:
            for j in range(12):
                if j==0 or j==11:
                    k='PortGalena' if y>-111 else 'FenLoam'
                    facet(m,k,[last[j],last[j+1],row[j+1],row[j]],P(0,-1.01))
                else:
                    k=('Reef'if j in [1,10] else 'PortPewter'if j in [2,9] else 'PortDampStone' if j in [4,7] else 'PortCobble')if y>-130 else ('PortDampStone'if j in [4,7]else 'FenLoam'if j in [1,2,9,10]else 'Reef')
                    panel(m,k,last[j],last[j+1],row[j+1],row[j])
            if -100<y<184:
                for s in [1,10]:
                    stick(m,'CapeMarl',at(last[s],z=.028),at(row[s],z=.028),.217,.154)
                if -52<y<54:
                    for side in (-1,1):
                        stick(m,'CapeGris',P(4.438*side,-.144),at(P(4.438*side,-.144),y=-1),1.024,.42)
                if y<-74 or y>84:
                    if i%18==0:
                        s=(-1)**(i//18)
                        k=P(3.72*s)
                        line(m,'PortTarOak',at(k,z=-.4),at(k,z=2.79),.118,.085)
                        sconce(m,k[0]+s*.381,y,z+2.46,-s)
            elif y<-144 and i%23==0:
                u=(-1)**i;pt=P(u*4.283,-.19)
                chip(m,'CapeGris',pt,(.412,.442,2.38),q.uniform(0,39))
                line(m,'gold',at(pt,z=.609),at(pt,z=.702),.304,n=8)
        last=row
    return m

def trail(m,name,info,center):
    q=m.rng
    path=[tuple((v-y)/100 for v,y in zip(p,center+[center[2]]*3))for p in info['path']]
    L,R=info.get('span',(-4,-2))
    w=info['width'];style=info['style']
    cart=style=='cart';stone=style=='paved'
    markers=[];last=None
    for i,(x,y,z,h,l,r) in enumerate(path):
        a,b=path[max(0,i-1)][:2];c,d=path[min(len(path)-1,i+1)][:2]
        t=atan2(d-b,c-a);sn=sin(t);cs=cos(t)
        def P(v,u=0,e=0):
            return x+e*cs-v*sn,y+e*sn+v*cs,z+u
        span=L<=i<=R
        s=w if span or name=='Slip'else w*(1+.051*sin(.538*i)+.055*cos(.158*i)+q.uniform(-.041,.039))
        cross=max(-.09,min(.09,(r-l)*.26))if not span else 0
        if name=='Slip':
            cross=(r-l)*.5*max(0,1-i*.125)
            if i<8:z-=max(0,z-h-.084)*(1-i/8)
        if name=='Ford':
            cross=max(-.28,min(.28,(r-l)*.25))
            if i>=len(path)-6:
                taper=(i-len(path)+7)/6
                cross=cross*(1-taper)-.269*taper
                z-=.245*taper
        if span:
            row=[P(-s,-.21),P(-s),P(-s*.71),P(-s*.49),P(0),P(s*.49),P(s*.71),P(s),P(s,-.21)]
        else:
            row=[P(-s-.33,min(l-z-.43,-.46)),P(-s,-cross-.079),P(-s*.73,-.73*cross-.028),P(-s*.47,-.47*cross-.042),P(0),P(s*.47,.47*cross-.042),P(s*.73,.73*cross-.028),P(s,cross-.079),P(s+.33,min(r-z-.43,-.46))]
        if last:
            if L<i<=R:
                for j in [0,7]:facet(m,'PortTarOak',[last[j],last[j+1],row[j+1],row[j]],P(0,-.52))
                panel(m,'PortTarOak',at(last[1],z=-.053),at(last[7],z=-.053),at(row[7],z=-.053),at(row[1],z=-.053))
                def blend(j,f):return tuple(a+(b-a)*f for a,b in zip(last[j],row[j]))
                for l0 in range(6):
                    f=l0/6;g=f+.161
                    mat=q.choice(['WaterOak','SplitAlder','PortTarOak','WaterOak','SmokeLarch'])
                    panel(m,mat,blend(1,f),blend(7,f),blend(7,g),blend(1,g))
                # Continuous supporting timbers and handrails. The bottom deck
                # is under the boards so a plank seam never opens onto water.
                for side,j in [(-1,1),(1,7)]:
                    stick(m,'PortTarOak',at(last[j],z=-.232),at(row[j],z=-.232),.227,.408)
                    if i==R and name in ('Winch','Mire'):continue
                    for dz,u0 in [(1.078,.127),(.436,.078)]:
                        stick(m,'WaterOak'if dz>1 else 'PortTarOak',at(last[j],z=dz),at(row[j],z=dz),u0,.114)
                if (i-L)%4==0 and i-L>=4:
                    for side,j in [(-1,1),(1,7)]:
                        stick(m,'PortTarOak',at(row[j],z=-1.92),at(path[i-2][:3],z=-.286),.158,.187)
            else:
                for j in range(8):
                    if j in [0,7]:
                        facet(m,'PortLichen'if z-h>.48 else 'FenLoam',[last[j],last[j+1],row[j+1],row[j]],P(0,-1.15))
                    else:
                        if stone:mat='Reef' if j in [1,6]else 'PortCobble'
                        elif cart:mat='FenLoam'if j in [1,6]else 'PortDampStone'if j in [2,5]else 'Reef'
                        else:mat='PortLichen' if j in [1,6]else 'FenLoam'
                        panel(m,mat,last[j],last[j+1],row[j+1],row[j])
                if i in (L,R+1):
                    endrow=row if i==L else last
                    for j in (1,7):stick(m,'CapeGris',at(endrow[j],z=-1.16),at(endrow[j],z=-.045),.52)
                    stick(m,'Reef',at(endrow[1],z=-.62),at(endrow[7],z=-.62),.65,1.076)
        if span and ((i-L)%2==0 or i==R):
            if (i-L)%4==0 or i==R:
                stick(m,'PortTarOak',P(-s-.27,-.409),P(s+.27,-.409),.279,.27)
                for side in (-1,1):
                    line(m,'PortTarOak',P(side*s,h-z-1.67),P(side*s,-.26),.206,.174,n=8)
                    stick(m,'WaterOak',P(side*s,-1.892),P(side*s*.21,-.51),.204)
                    line(m,'PortPewter',P(side*s,-.685),P(side*s,-.553),.217,n=9)
            for side,j in [(-1,1),(1,7)]:
                if i==R and name in ('Winch','Mire'):continue
                stick(m,'PortTarOak',P(side*s,-.436),P(side*s,1.163),.163)
                line(m,'PortPewter',P(side*s,1.121),P(side*s,1.213),.156,.128,n=8)
                if i in [L,R] and (i==L or side>0):
                    line(m,'PortTarOak',P(side*s,1.204),P(side*s,2.18),.079,n=8)
                    for mat,z1,z2,r1,r2 in [('PortGreenCopper',2.08,2.164,.119,.237),('PortGlow2',2.164,2.501,.143,.143),('PortGreenCopper',2.501,2.675,.277,.051)]:
                        line(m,mat,P(side*s,z1),P(side*s,z2),r1,r2,n=8)
                    for a in range(4):
                        o=cos(a*pi/2)*.153;e=sin(a*pi/2)*.153
                        line(m,'PortPewter',P(side*s+o,2.16,e),P(side*s+o,2.512,e),.016,n=4)
                    if side<0:markers.append(P(side*s,2.36))
        elif not span and i>3 and i<len(path)-4:
            if i%31==9 and (i<L-5 or i>R+4):
                v=(-1)**i*(s+.477)
                chip(m,'CapeGris',P(v,-.37),(.442,.417,2.284),degrees(t))
                line(m,'PortPewter',P(v,.53),P(v,.605),.302,n=7)
            if i%4==1:
                u0=(-1)**(i//4)
                for _ in range(q.randint(2,5)):
                    v=u0*(s+q.uniform(-.163,.226))
                    box(m,q.choice(['Reef','PortLichen','CapeGris']),P(v,-.157+cross*u0,q.uniform(-.63,.65)),(q.uniform(.111,.384),q.uniform(.109,.246),.244),q.uniform(0,90),q.uniform(-18,18))
        last=row
    return [[v+100*u for v,u in zip(center,p)]for p in markers]


def highroad(m,key,info,center):
    # The painted right of way already has landscape collision. Do not cap the
    # whole road with a new horizontal slab. Drape both shoulders separately.
    q=m.rng
    path=[tuple((v-y)/100 for v,y in zip(p,center+[center[2]]*2))for p in info['path']]
    last=None
    for i,(x,y,z,left,right) in enumerate(path):
        a,b=path[max(0,i-1)][:2];c,d=path[min(len(path)-1,i+1)][:2]
        t=atan2(d-b,c-a)
        s=info['width']
        def P(v,u=0):
            k=(right if v>0 else left)-z
            return x-sin(t)*v,y+cos(t)*v,z+abs(v/s)*k+u
        sign=-1 if i%2 else 1
        L=s*(.943+.049*sin(i*.158)+q.uniform(-.041,.033))
        R=s*(.958+.051*cos(i*.162)+q.uniform(-.029,.041))
        gauge=min(s*.45,.951)+.067*sin(i*.0951)
        w=.145+.053*sin(i*.37)+q.uniform(-.036,.026)
        row=[P(-L*1.12,-.205),P(-L,.039),P(-gauge-w,.072),P(-gauge+w,.072),P(0,.082),P(gauge-w,.071),P(gauge+w,.071),P(R,.039),P(R*1.13,-.205)]
        if last:
            for j in range(8):
                mat='FenLoam' if j in (0,7)else 'PortDampStone' if j in (2,5)else 'Reef' if s>2.42 else 'FenLoam'
                if key.startswith(('Parish','Station','Toll'))and j not in (0,2,5,7):mat='PortCobble'
                panel(m,mat,last[j],last[j+1],row[j+1],row[j])
        last=row
    return m


def finger(m,phi,kind):
    # A two-sided painted wayboard with raised brass figure. +x points along the trail.
    a=radians(phi);q=m.rng
    def p(x,y,z):return x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),z
    def beam0(x,y,X,Y,r=.022,mat='gold'):
        for s in (-1,1):
            line(m,mat,p(x,.091*s,1.98+y),p(X,.091*s,1.98+Y),r,n=6)
    def mark(pts,r=.022):
        for a,b in zip(pts,pts[1:]):beam0(*a,*b,r)
    def circle(x,y,r):
        mark([(x+cos(i*pi/7)*r,y+sin(i*pi/7)*r)for i in range(15)],.014)
    for z,b,t,r in [(-.61,.12,.19,.175),(.12,.34,.147,.147),(.34,2.52,.11,.092),(2.52,2.61,.142,.133),(2.61,2.86,.127,.025)]:
        line(m,'PortGreenCopper'if z>=2.52 or z==.12 else 'PortTarOak',p(0,0,z),p(0,0,b),t,r,9)
    for t in (.63,1.53,2.39):
        line(m,'PortPewter',p(0,0,t),p(0,0,t+.061),.121,n=10)
    chip(m,'CapeGris',(0,0,-.116),(.623,.586,.545),phi)
    box(m,'PortTarOak',p(.37,0,1.98),(1.392,.125,.578),phi)
    box(m,'PortGreenCopper',p(.39,0,1.98),(1.275,.153,.477),phi)
    for s in (-1,1):
        stick(m,'WaterOak',p(1,0,1.98+s*.224),p(1.292,0,1.98),.129,.134)
        beam0(-.25,.25*s,1.005,.25*s,.018)
        line(m,'gold',p(-.171,-.101,1.98+s*.131),p(-.171,.101,1.98+s*.131),.032,n=8)
    mark([(.747,.114),(.923,0),(.747,-.114)],.029)
    beam0(.573,0,.901,0,.026)
    if kind=='port':
        circle(.275,.148,.043);mark([(.275,.105),(.275,-.149)]);mark([(.078,-.044),(.275,-.157),(.468,-.044)]);beam0(.163,.035,.382,.035)
    elif kind=='fungi':
        mark([(.073,.008),(.132,.093),(.247,.154),(.36,.127),(.468,.018),(.073,.008)])
        mark([(.237,0),(.178,-.146),(.329,-.146),(.302,0)])
    elif kind=='fish':
        mark([(.044,.094),(.409,-.087),(.51,0),(.409,.094),(.044,-.094),(.044,.094)])
        circle(.398,.006,.02)
    elif kind=='hive':
        for x,y in [(.194,.079),(.336,.079),(.265,-.053)]:mark([(x+.081*cos(pi*t/3+pi/6),y+.081*sin(pi*t/3+pi/6))for t in range(7)],.014)
    elif kind=='oak':
        mark([(.062,-.064),(.166,.086),(.41,.146),(.421,-.02),(.31,-.108),(.062,-.064)])
        beam0(.024,-.152,.375,.104,.016)
    elif kind in ['tower','shrine']:
        mark([(.13,-.147),(.13,.04),(.249,.165),(.393,.04),(.393,-.147),(.13,-.147)])
        beam0(.26,.021,.26,-.138,.029)
    else:
        mark([(.046,-.131),(.169,.142),(.279,.021),(.382,.131),(.488,-.131),(.046,-.131)])
        if kind=='ore':beam0(.166,-.121,.306,.066)
    stick(m,'PortTarOak',p(0,0,1.261),p(.56,0,1.678),.094,.096)
    return m

