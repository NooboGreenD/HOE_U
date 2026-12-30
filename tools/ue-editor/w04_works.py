"""High rock combs, open-cast workings, drainage and timber frames."""
from w04_manor import *
from w04_domain import *

def spire(m,x,y,h,w,H,d):
    q=m.rng
    n=q.randrange(6,10);seam=q.uniform(-.31,.18);length=q.uniform(.51,.91)
    def shift(a,b,c):
        return x+cos(d)*a-sin(d)*b,y+sin(d)*a+cos(d)*b,h+c
    ch=[q.uniform(.71,1.28)for _ in range(n)]
    lean=q.uniform(-.27,-.11)*H;run=H*q.uniform(.0,.13)
    stones=['CapeGris','PortDampStone','CapeMarl','Reef','PortLichen']
    faces=[q.choice([0,0,0,0,1,1,2,3])for i in ch]
    row=None
    for level,(f,base) in enumerate([(-.47,1.26),(.14,1.11),(.34,1.03),(.51,.81),(.77,.63),(.93,.266),(1.,.049)]):
        rim=[]
        for i in range(n):
            angle=tau*i/n+seam+.04*sin(level*2.+i)
            a=w*ch[i]*base*q.uniform(.93,1.07)*cos(angle)
            b=w*length*base*ch[i]*sin(angle)
            z=f*H+(.32*a+.137*b+q.uniform(-.062,.062)*w)
            rim.append(shift(a+lean*f,b+run*f,z))
        if row:
            mid=shift(lean*(f+prev)*.5,run*(f+prev)*.5,H*(f+prev)*.5)
            for i in range(n):
                mat=stones[faces[i]]if q.random()>.084 else 'PortLichen'
                tint=q.uniform(.72,.93)*(1.08 if level>3 else .91)
                for pts in [[row[i-1],row[i],rim[i]],[rim[i],rim[i-1],row[i-1]]]:facet(m,mat,pts,mid,tint)
        prev=f;row=rim
    for i in range(n):facet(m,'CapeMarl',[row[i-1],row[i],shift(lean,run,H+.019*w)],shift(lean,run,H-.6))
def fangs():
    m=Mesh(376132)
    for record in read('fangs'):spire(m,*record)
    return m

def pal():
    for k in ('Wheat','Rye','Stubble','Oats','Plough','Cart','Rut'):
        art.pal[k]=u.load_asset('/Game/HOE/World/West/Violet/M_W06_Croft'+k)
        assert art.pal[k]


def plateau(m,k,a,b,c,d):
    for pts in ((a,b,c),(a,c,d)):
        mid=tuple(sum(v)/3 for v in zip(*pts))
        facet(m,k,pts,at(mid,z=-3))
def inner(m,k,a,b,c,d):
    for pts in ((a,b,c),(a,c,d)):
        xy=tuple(sum(v)/3 for v in zip(*pts))
        facet(m,k,pts,(xy[0]+(xy[0]-CX)*.18,xy[1]+(xy[1]-CY)*.18,xy[2]))

def roof(j):
    if j>=N:return ring(j-N,-6)
    return polar(126.-20*j/N+6+8*min(1,j/30),tval(j),-98.)
def profile(j,l):
    low=ring(j,6);high=roof(j)
    # Large joint planes break through several beds, with tilted strata and low scree at their foot.
    f=[0,.105,.174,.322,.38,.569,.726,.789,.947,1.][l]
    J=j+11
    d=(1.03*sin(J*.42)+.475*sin(J*1.763)+1.08*cos(4.327*l+.19*J)+.71*sin(J*1.88+l))*(sin(f*pi)**.511)
    a=mix(low,high,f)
    return at(a,d*cos(tval(j)+ROT),d*sin(tval(j)+ROT),sin(f*pi)*(.91*sin(.234*J+l)+.67*cos(.416*J)+.32*sin(J*2.821+.21*l)))
def pitface(m,j,portal_side=False):
    a=ring(j,6);b=ring(j+1,6)
    mat=['CapeMarl','CapeGris','Reef','PortDampStone','CapeGris','CapeMarl','Reef','CapeGris','CapeMarl']
    for l in range(9):
        def f(k,h):
            p=profile(k,h)
            if portal_side:
                if h==0:return ring(k,6,6)
                return mix(p,roof(k),6./max(6.,roof(k)[2]-depth(k)))
            return p
        inner(m,mat[l],f(j,l),f(j+1,l),f(j+1,l+1),f(j,l+1))
def pitmouth(m,i):
    j,n=portal(i)
    for k in range(j-n,j+n):
        low,high=ring(k,6),ring(k+1,6)
        plateau(m,'Cart',low,high,ring(k+1,21),ring(k,21))
        facet(m,'CapeGris',[ring(k,6,6),ring(k+1,6,6),ring(k+1,21,6),ring(k,21,6)],ring(k,15,12))
    for sign in (-1,1):
        a=j+n*sign
        facet(m,'Reef',[ring(a,6),ring(a,21),ring(a,21,6),ring(a,6,6)],ring(a+2*sign,12,3))
        for k in range(6):
            pos=lambda d,h:ring(a,d,h)
            stick(m,'PortGalena',pos(6+k*2.5,2.4+.84*cos(k*.73)),pos(8.5+k*2.5,2.4+.84*cos((k+1)*.73)),.264)
    def pt(d,w,h):
        return mix(ring(j,d,h),ring(j+(-n if w<0 else n),d,h),abs(w))
    for k in range(6):
        d=5.484+k*2.94
        for sign in (-1,1):
            stick(m,'PortTarOak',pt(d,.86*sign,-.04),pt(d,.86*sign,5.62),.44)
            for h in (.24,4.73,5.11):stick(m,'Pitch',pt(d,.86*sign,h),pt(d,.86*sign,h+.139),.486)
            stick(m,'WaterOak',pt(d,.86*sign,3.85),pt(d,.534*sign,5.61),.347)
            if k>0:stick(m,'SmokeLarch',pt(d,.915*sign,4.613),pt(d-2.94,.915*sign,4.613),.336)
        stick(m,'PortTarOak',pt(d,-1.092,5.7),pt(d,1.092,5.7),.61,.64)
        if k%2==0:
            s=(-1)**(k//2+i)
            stick(m,'Pitch',pt(d,.762*s,4.39),pt(d,.634*s,3.91),.082)
            lamp(m,pt(d,.634*s,3.2),.811)
    stick(m,'WaterOak',pt(5.41,-1.18,6.17),pt(5.41,1.18,6.17),.814,.834)
    for m0 in range(i+1):
        w=(m0-.5*i)*.077
        stick(m,'gold',pt(4.97,w,5.904),pt(4.97,w,6.404),.126)
def stop(i):
    m=Mesh(7811+i);j,n=portal(i)
    for k in range(j-n,j+n):
        inner(m,'Reef',ring(k,20.86,-.1),ring(k+1,20.86,-.1),ring(k+1,20.86,6.13),ring(k,20.86,6.13))
        for h in (.49,1.238,2.84,4.54):
            stick(m,'PortTarOak',ring(k,20.68,h),ring(k+1,20.68,h),.34)
        stick(m,'WaterOak',ring(k,20.53,.39),ring(k+1,20.53,4.57),.22)
    return m
def hollow_v2():
    m=Mesh(9915);q=m.rng
    h=heightmap(read('bowl'))
    def lip(r,j):
        x,y,_=polar(r,tval(j),0);z=h(x,y)
        return x,y,-98. if r==139 else z+.169 if r==160 else z-.38 if r==166 else (-98+(z+98)*.399+.166)
    for j in range(N):
        plateau(m,'Cart',roof(j),roof(j+1),lip(139,j+1),lip(139,j))
        for a,b in [(139,148),(148,160),(160,166)]:
            plateau(m,'CapeMarl'if a==139 else 'FenLoam',lip(a,j),lip(a,j+1),lip(b,j+1),lip(b,j))
    for j in range(N*turns):
        k,n=portal(j//N)
        def p(j,d):return ring(j,d)
        for d,e,mat in [(-6,-4,'CapeMarl'),(-4,4,'Cart'),(4,6,'CapeMarl')]:
            plateau(m,mat,p(j,d),p(j+1,d),p(j+1,e),p(j,e))
        pitface(m,j,k-n<=j<k+n)
        if j in (k-n,k+n):
            for l in range(9):
                a,b=profile(j,l),profile(j,l+1)
                f=6/(roof(j)[2]-depth(j))
                inside=ring(j+(-1 if j==k-n else 1),6,5)
                for trip in ((a,b,mix(b,roof(j),f)),(a,mix(b,roof(j),f),mix(a,roof(j),f))):
                    facet(m,'CapeGris',trip,inside)
        if j>=4*N:
            def floor(k):return polar(32.-12*(k-4*N)/N,tval(k),-298.)
            inner(m,'CapeGris',ring(j,-6),ring(j+1,-6),floor(j+1),floor(j))
            facet(m,'Cart',[floor(j),floor(j+1),(CX,CY,-298)],(CX,CY,-307))
    for i in range(5):pitmouth(m,i)
    return m


def boulder(m,c,dim,yaw,mat=None,angular=.22):
    q=m.rng
    mat=mat or q.choice(['CapeGris','CapeMarl','PortDampStone','CapeGris','Reef'])
    x,y,z=dim
    def vert(j,upper):
        a=tau*(j+.21*upper)/5
        r=q.uniform(1-angular,1+angular)*(.74 if upper else 1)
        return local((cos(a)*r*x,sin(a)*r*y,z*((.748 if upper else -.83)+q.uniform(-angular,angular))+.24*cos(a)*z),c,yaw)
    low=[vert(j,0)for j in range(5)];high=[vert(j,1)for j in range(5)]
    for j in range(5):facet(m,mat,[low[j-1],low[j],high[j],high[j-1]],c)
    facet(m,mat,high,c);facet(m,mat,low,c)
def strata():
    m=Mesh(16755);q=m.rng
    for j in range(1200):
        i=j//N;k,n=portal(i)
        if abs(j-k)<n+4 or j<18:continue
        L=dist(ring(j,6),ring(j+1,6))
        a,b=ring(j,6),roof(j)
        t=degrees(atan2(b[1]-a[1],b[0]-a[0]))
        h=b[2]-a[2]
        if h<6:continue
        seam=2.2*sin(j*.19)+1.2*sin(j*.89)
        for f in [0.109,.348,.62,.86]:
            if q.random()<.258:continue
            u=f+seam/h+q.uniform(-.041,.041)
            if u<.05 or u>.984:continue
            c=mix(a,b,u)
            width=q.uniform(1.04,2.52)
            sh=q.choice(['CapeMarl','CapeGris','CapeGris','PortDampStone'])
            boulder(m,c,(width,L*q.uniform(.57,1.14),h*q.uniform(.083,.229)),t+q.uniform(-23,23),sh,.186)
    return m
def shingle():
    m=Mesh(18441);q=m.rng
    def talus(p,rad,big=False):
        for i in range(33 if big else 14):
            a=2.399*i;f=i/(34 if big else 15)
            w=rad*(1.15-f)*q.uniform(.183,.646)
            boulder(m,at(p,f*rad*cos(a),f*rad*sin(a),.282*w),(w,w*.746,w*q.uniform(.38,.93)),q.randrange(180))
    for j in range(0,1200,3):
        k,n=portal(j//N)
        if abs(j-k)<n+5 or q.random()<.33:continue
        talus(ring(j,4.918,.008),q.uniform(.72,2.78))
    for j in range(3,N,2):
        if j>235:continue
        s=q.uniform(139.46,146.47)
        a=tval(j);p=polar(s,a,-98)
        talus(p,q.uniform(1.35,4.87))
    for i in range(17):
        talus(polar(q.uniform(11,17),tval(10+i*12),-298),q.uniform(1.2,3.8))
    return m
def burdens():
    m=Mesh(34643);q=m.rng
    h=heightmap(read('bowl'))
    for i in range(790):
        j=q.uniform(4,235)
        if min(abs(j-t)for t in [15,42,49,85,113,144,157,187,209,221])<3:continue
        r=q.uniform(142,178)
        x,y,_=polar(r,tval(j),0)
        z=h(x,y)
        if r<148:z=-98+(z+98)*.399*max(0,(r-139)/9)
        elif r<160:z=-98+(z+98)*(.399+.601*(r-148)/12)
        w=q.uniform(.68,3.395)*(1.+.62*cos(j*.23))
        boulder(m,(x,y,z-.18*w),(w,w*q.uniform(.64,1.38),w*q.uniform(.36,1.49)),q.uniform(0,180))
    # Scarps at the outer toe of the castle crags mask the contact with the grass.
    for x,y,z,w,H,d in read('fangs'):
        if y<119 or w<3:continue
        boulder(m,(x,y,z-.72),(w*1.16,w*.91,w*.88),degrees(d),'CapeGris')
    return m


def workshop(m,org,yaw,size=1.,openfront=False):
    q=m.rng
    def p(x,y,z):return local((x*size,y*size,z*size),org,yaw)
    def beam0(a,b,w,k='PortTarOak'):stick(m,k,p(*a),p(*b),w*size)
    box(m,'Reef',p(0,0,-1.12),(6.76*size,9.12*size,2.52*size),yaw)
    for s in (-1,1):
        for y in (-4.2,0,4.2):beam0((3.11*s,y,-.1),(3.11*s,y,4.21),.355)
        if s==1 or not openfront:
            for i in range(13):
                if s<0 and i<9:
                    for side in (-1,1):box(m,'SmokeLarch',p(3.14*s,2.84*side,.329+i*.294),(.17*size,2.767*size,.281*size),yaw)
                else:box(m,'SmokeLarch',p(3.14*s,0,.329+i*.294),(.189*size,8.52*size,.282*size),yaw)
        for i in range(13):box(m,'WaterOak',p(0,s*4.18,.329+i*.294),(6.29*size,.178*size,.28*size),yaw)
        for t in (-1,1):
            beam0((3.22*s,4.29*t,2.09),(1.36*s,4.29*t,3.98),.261)
            beam0((3.22*s,4.29*t,4.01),(0,4.29*t,6.21),.286)
        facet(m,'PortTarOak',[p(-3.17,s*4.18,3.96),p(3.17,s*4.18,3.96),p(0,s*4.18,6.17)],p(0,0,4))
        for i in range(18):
            y=(i-8.5)*.546
            a=p(3.981*s,y,3.689+q.uniform(-.11,.1));b=p(0,y,6.421)
            stick(m,'WaxShakes'if i%4 else 'WaterOak',a,b,.542*size,.184*size)
        for h in (.38,4.119):beam0((-3.306,s*4.29,h),(3.306,s*4.29,h),.281)
    beam0((0,-5,6.45),(0,5,6.45),.283)
    a=p(-3.264,1.63,2.758)
    lamp(m,a,.524*size)
    for j in range(4):box(m,'WaterOak',p(-3.28-j*.299,0,.104-j*.104),(.36*size,2.32*size,.165*size),yaw)
def derrick(m,org,t,scale,length):
    def p(x,y,z):return local((scale*x,scale*y,scale*z),org,t)
    def B(a,b,width,k='PortTarOak'):stick(m,k,p(*a),p(*b),width*scale)
    for i in range(5):
        h=i*4.67;a=4.2-i*.47;b=a-.47
        for sign in (-1,1):
            for d in (-1,1):
                B((sign*a,d*a,h-.13),(sign*b,d*b,h+4.78),.54)
                B((sign*a,d*a,h+.11),(-sign*b,d*b,h+4.56),.278,'WaterOak')
                B((sign*a,d*a,h+.09),(sign*b,-d*b,h+4.57),.277,'WaterOak')
                if i==0:box(m,'Reef',p(sign*a,d*a,-1.23),(1.37*scale,1.37*scale,3.93*scale),t)
            B((-b,sign*b,h+4.67),(b,sign*b,h+4.67),.39)
            B((sign*b,-b,h+4.67),(sign*b,b,h+4.67),.39)
    for h,w in ((9.4,4.6),(23.43,3.52)):
        box(m,'SmokeLarch',p(0,0,h),(2*w*scale,2*w*scale,.45*scale),t)
        for d in (-1,1):
            for x in (-w,0,w):B((x,d*w,h),(x,d*w,h+1.55),.171)
            B((-w,d*w,h+1.38),(w,d*w,h+1.38),.174)
            B((d*w,-w,h+1.38),(d*w,w,h+1.38),.174)
    for s in (-1,1):
        for d in (-1,1):B((s*2.7,d*2.5,23.49),(s*2.7,d*2.5,28.239),.343)
        B((-3.4,s*2.56,27.87),(3.4,s*2.56,27.87),.346)
        stick(m,'WaxShakes',p(0,0,30.26),p(0,3.46*s,27.71),7.2*scale,.331*scale)
        B((-9,.59*s,26.24),(18,.59*s,26.24),.671)
        B((-2.64,.58*s,19.37),(-12,.58*s,26.24),.37)
        B((2.64,.58*s,18.55),(11,.58*s,26.24),.54)
        B((0,.63*s,31.28),(15,.63*s,26.31),.109,'Pitch')
        B((-8,.63*s,26.31),(0,.63*s,31.28),.109,'Pitch')
    box(m,'Reef',p(-8,0,24.36),(3.83*scale,2.27*scale,3.85*scale),t)
    for x in [0,16.9]:
        line(m,'Pitch',p(x,-1,26.18),p(x,1,26.18),1.14*scale,None,16)
        line(m,'gold',p(x,-1.02,26.18),p(x,1.02,26.18),.43*scale,None,12)
    B((0,0,25.9),(0,0,31.58),.37)
    for s in (-1,1):
        B((16.87,.33*s,26.21),(16.87,.33*s,-length+2),.098,'Pitch')
        for d in (-1,1):B((16.87,.33*s,-length+2),(16.87+d*1.73,1.27*s,-length),.12,'iron')
    chip(m,'CapeMarl',p(16.87,0,-length-.863),(3.69*scale,2.713*scale,2.28*scale),t,.13)
    for i in range(21):B((3.67,-3.22+i*.021,9.47+i*.658),(3.67,-2.16+i*.021,9.47+i*.658),.123)
    for y in (-3.22,-2.16):B((3.67,y,9.44),(3.67,y+.43,23.56),.139)
    lamp(m,p(3.42,-3.46,23.72),.87*scale)
def inward(p):
    return degrees(atan2(CY-p[1],CX-p[0]))
def derricks():
    m=Mesh(1439);q=m.rng
    for j,size in [(42,1.38),(151,1.11),(209,.92)]:
        loc=140.-20*j/N+2.6
        org=polar(loc,tval(j),-97.85)
        box(m,'PortTarOak',at(org,z=-.19),(9.94*size,9.94*size,.652),inward(org))
        for sign in (-1,1):
            stick(m,'WaterOak',local((5.*size,sign*4*size,-.31),org,inward(org)),local((-3.*size,sign*4*size,-7.56),org,inward(org)),.693)
        derrick(m,org,inward(org),size,1.9 if j==42 else 17.4)
    for i,j in enumerate((16,48,91,112,144,187,221)):
        org=polar(142.85,tval(j),-97.51)
        workshop(m,org,inward(org)+180,1.17 if i%2 else 1.53,i%3==0)
        for k in range(4):
            p=local((-4.,8.7+k*1.8,-.4),org,inward(org))
            chip(m,'SmokeLarch',p,(1.431,1.546,2.29),q.randrange(180),.026)
    for x,y,t,size in ((-9.,12.,133,.85),(8.3,9.,28.,1.),(4.,-17.,-79.,.81)):
        workshop(m,(CX+x,CY+y,-297.89),t,size,True)
    p=(CX+11.82,CY-6.37,-297.72)
    derrick(m,p,161,.65,-5.27)
    for i in range(5):
        k,n=portal(i)
        for j in (k-n-9,k+n+8):
            pos=ring(j,4.547,.282)
            workshop(m,pos,inward(pos)+180,.526,True)
        for j in range(i*N+8,(i+1)*N,7):
            if j<=k+n+1 and j+7>=k-n-1 or (j%N>226):continue
            r=ring(j,-5.63)
            stick(m,'WaterOak',at(r,z=-.17),at(r,z=1.37),.21)
            if j%3==0:lamp(m,at(r,z=1.34),.596)
            for w in range(7):
                stick(m,'SmokeLarch',ring(j+w,-5.63,1.11),ring(j+w+1,-5.63,1.11),.122)
    return m


def handcart(m,c,t,ore=False):
    q=m.rng
    def p(x,y,z):return local((x,y,z),c,t)
    box(m,'SmokeLarch',p(0,0,.739),(3.262,1.48,.19),t)
    for s in (-1,1):
        for i in range(3):
            box(m,'WaterOak',p(0,.728*s,.924+i*.172),(3.166,.084,.144),t)
            box(m,'SmokeLarch',p(s*1.551,0,.924+i*.172),(.106,1.417,.144),t)
        for x in (-1.04,1.04):
            line(m,'Pitch',p(x,-1.046,.538),p(x,1.046,.538),.116,None,8)
            line(m,'WaterOak',p(x,.874*s,.54),p(x,1.036*s,.54),.516,None,11)
            line(m,'PortGalena',p(x,1.036*s,.54),p(x,1.132*s,.54),.177,None,8)
            for i in range(3):
                a=tau*i/6
                stick(m,'PortTarOak',p(x-.479*cos(a),1.043*s,.541-.479*sin(a)),p(x+.479*cos(a),1.043*s,.541+.479*sin(a)),.067)
        stick(m,'PortTarOak',p(1.09,s*.6,.68),p(4.253,s*.46,.088),.099)
    for i in range(8):
        if ore:boulder(m,p(q.uniform(-1.3,1.3),q.uniform(-.42,.42),1.44),(.476,.314,.328),t)
        else:box(m,'SmokeLarch',p(-1.06+(i%4)*.673,.613*(i//4)-.36,1.22),(.616,.59,.78),t)
def fittings():
    m=Mesh(3256);q=m.rng
    for i in range(5):
        j,n=portal(i)
        for d in (-1,1):
            t=j+(n+4)*d;a=ring(t,3.456,.086);b=ring(t+1,3.456)
            handcart(m,a,degrees(atan2(b[1]-a[1],b[0]-a[0]))+(0 if d>0 else 180),True)
        # Ganged timber winches at the lips, braced against the rock.
        for k in ([68,179] if i%2==0 else [42,138,209]):
            t=i*N+k
            foot=ring(t,3.96,-.13);crown=roof(t);axis=inward(foot)+90
            if abs(t-j)<24:continue
            def offset(p,l,r=0,h=0):return local((l,r,h),p,axis)
            H=dist(foot,crown)
            for s in (-1,1):
                stick(m,'PortTarOak',offset(foot,s*.771),offset(crown,s*.771,0,1.942),.286)
                for side in (-1,1):
                    stick(m,'SmokeLarch',offset(crown,s*2.07,side*1.52,-3.38),offset(crown,s*2.07,side*1.52,4.59),.371)
                    stick(m,'WaterOak',offset(crown,s*2.07,side*1.52,.1),offset(crown,-s*2.07,side*1.52,3.341),.26)
                stick(m,'WaterOak',offset(crown,s*2.07,-2.36,4.273),offset(crown,s*2.07,2.24,4.273),.593)
            for h in range(ceil(H/.512)):
                a=mix(foot,crown,h*.512/H)
                stick(m,'WaterOak',offset(a,-.808),offset(a,.807),.118,.114)
            stick(m,'PortTarOak',offset(crown,-2.38,1.32,4.322),offset(crown,2.38,1.32,4.322),.52)
            line(m,'iron',offset(crown,-1.68,1.33,3.8),offset(crown,1.67,1.33,3.8),.407,None,10)
            lamp(m,offset(crown,2.08,1.59,3.467),.719)
    for j in (20,62,81,135,166,200,230):
        pos=polar(136.14,tval(j),-97.92)
        handcart(m,pos,inward(pos)-90,j%2==0)
    handcart(m,(CX+2.76,CY+4.255,-297.96),-7,True)
    # Puddle in the sump with a ring of spoil, well away from the floor landing.
    pool=(CX-8.6,CY-11.79,-297.929)
    line(m,'PortGreenCopper',pool,at(pool,z=.049),2.646,2.568,14)
    for j in range(24):
        a=tau*j/24;boulder(m,at(pool,2.72*cos(a),2.85*sin(a)),(.477,.576,.329),degrees(a))
    for j in range(0,N,2):
        u=(4*N+j)
        f=j/N
        if f>.92:continue
        low=polar(32-12*f,tval(j),-298)
        for i in range(3):
            p=mix(low,ring(u,-6),q.uniform(.08,.81))
            w=q.uniform(1.614,3.22)
            boulder(m,p,(w,w*.689,(1.28-f)*q.uniform(2.77,6.51)),inward(p))
    return m


def hedging():
    m=Mesh(42788);q=m.rng
    for i,(x,y,z,t) in enumerate(read('granges')):
        G=heightmap(read('croft%d'%i))
        def p(a,b,h=0):
            X,Y,_=local((a,b,0),(x,y,0),t)
            return X,Y,G(X,Y)+.069+h
        def rail(a,b):
            n=ceil(dist(a,b)/2.84);past=None
            for j in range(n+1):
                u,v=mix(a,b,j/n);loc=p(u,v)
                line(m,'PortTarOak',at(loc,z=-.38),at(loc,q.uniform(-.07,.07),q.uniform(-.07,.07),q.uniform(1.09,1.34)),.124,.097,6)
                if past:
                    for h in (.48,.936):stick(m,'SmokeLarch',at(past,z=h),at(loc,z=h),.079,.138)
                past=loc
        for sign in (-1,1):
            for edge in (-1,1):
                rail((edge*41,sign*8.6),(edge*41,sign*32))
                rail((edge*41,sign*32),(edge*(3.74+3*i),sign*32))
                loc=p(edge*41,sign*8.6)
                line(m,'PortTarOak',at(loc,z=-.36),at(loc,z=2.63),.163,.111,8)
                lamp(m,at(loc,z=2.62),.537)
        rail((28,32),(28,12));rail((28,12),(39,12))
        rail((-7,32),(-7,23))
        rail((-41,-7.2),(-24,-7.2))
        well=p(1.9,12.34)
        for j in range(13):
            a=tau*j/13
            for k in range(3):
                theta=a+.23*(k%2)
                chip(m,'Reef',at(well,1.361*cos(theta),1.361*sin(theta),.19+.343*k),(.414,.65,.346),degrees(theta),.088)
        line(m,'PortGreenCopper',well,at(well,z=.347),1.288,None,16)
        for side in (-1,1):
            stick(m,'PortTarOak',at(well,0,1.33*side,-.13),at(well,0,1.33*side,3.54),.223)
            stick(m,'WaxShakes',at(well,1.921*side,0,2.964),at(well,0,0,3.875),3.842,.184)
        line(m,'SmokeLarch',at(well,0,-1.543,2.27),at(well,0,1.763,2.27),.18,None,8)
        line(m,'WaterOak',at(well,z=.345),at(well,z=2.242),.033,None,6)
        for j in range(12):
            a=31+(j%3)*2.437;b=-22+(j//3)*1.956
            chip(m,'WaterOak',p(a,b,.585),(1.6,1.442,1.222),t+q.uniform(-7,7),.051)
        for j in range(6):
            a=2.892*j-31
            line(m,'WaterOak',p(a,25,.403),p(a,29.241,.271),.341,.289,8)
        handcart(m,p(27,-9),t+61,False)
        if i==1:workshop(m,p(-21,-17,.22),t+74,1.36,True)
    lane=read('cartways')['LoadRoad']
    for i,(a,b) in enumerate(zip(lane,lane[1:])):
        def verge(loc,s):
            d=(s*.411,-s*.912)
            return at(loc,*d,loading_surface(i+int(loc==b),len(lane))+.006*abs(s))
        for u,v,material in [(-3.3,-1.04,'Cart'),(-1.04,-.73,'Rut'),(-.73,.73,'Cart'),(.73,1.04,'Rut'),(1.04,3.3,'Cart')]:
            plateau(m,material,verge(a,u),verge(a,v),verge(b,v),verge(b,u))
    return m


def gravel():
    # Irregular wheel marks and exposed pale bands cut the continuous visual of the winding bench.
    m=Mesh(73341);q=m.rng
    for j in range(1200):
        k,n=portal(j//N)
        def marks(k):
            off=.47*sin(.147*k)+.23*cos(.037*k)+.17*sin(k*.321)
            mid=.97+.056*sin(k*.19)
            w=.093+.08*(.55+.45*sin(.71*k))
            return [-4.18,-3.66+.292*sin(.441*k),off-mid-w,off-mid+w,off+mid-w,off+mid+w,3.664+.271*cos(.581*k),4.189]
        left,right=marks(j),marks(j+1)
        for t in (0,2,4,6):
            if t in (0,6):
                if q.random()<.25:continue
            elif (j+3*t)%36<3:continue
            a,b=left[t:t+2];u,v=right[t:t+2]
            mat='CapeMarl' if t in (0,6)else 'Rut'
            plateau(m,mat,ring(j,a,.043),ring(j,b,.043),ring(j+1,v,.043),ring(j+1,u,.043))
        if abs(j-k)<n+4:continue
        side=q.choice([-1,1])
        for r in range(2):
            lateral=side*q.uniform(3.66,5.63)
            p=ring(j+q.random(),lateral,.043)
            w=q.uniform(.057,.428)
            boulder(m,p,(w,w*.752,w*.653),q.uniform(0,180))
    for j in range(180):
        t=tval(j*1.336)
        p=polar(q.uniform(11,19),t,-297.96)
        if p[0]<CX and abs(p[1]-CY)<8:continue
        w=q.uniform(.125,.631)
        boulder(m,p,(w*.97,w,w*.69),q.uniform(0,180))
    return m

