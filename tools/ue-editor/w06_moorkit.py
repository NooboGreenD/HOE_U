"""Hand built West heath details. Local coordinates in metres."""
from w06_cliffkit import *
from math import *
def circle(r,t,z):return r*cos(t),r*sin(t),z
def bind(m,k,x,y,z,r,w,n=36):
    ring(m,k,(100*x,100*y,100*z),100*r,100*w,n)
def darkseed():
    m=Mesh(64082);q=m.rng
    def shell(t,z,f=0):
        r=3.57*sqrt(max(.001,1-((z-4.52)/6.43)**2))*(1-.18*(z-4.36)/6)
        r*=(.987+.015*sin(13*t+z*.44)+.008*sin(41*t+.19*z))
        return circle(r+f,t,z)
    rows=[]
    for i in range(34):
        z=4.52+6.428*sin(-1.049+i*(pi/2+1.049)/33)
        row=[shell(j*2*pi/72,z)for j in range(72)]
        if rows:
            a=rows[-1]
            for j in range(72):
                facet(m,'Nightglass' if j%6 else 'VeinBark',[a[j-1],a[j],row[j],row[j-1]],(0,0,4.52),q.uniform(.81,1))
        rows.append(row)
    line(m,'Nightglass',(0,0,10.92),(0,0,10.985),.23,.019,21)
    # Dendrites are embedded in the shell. Their roots remain below the devotional walk.
    for j in range(13):
        t=j*2*pi/13+.079
        prev=None
        for i in range(33):
            z=.18+i*.314
            th=t+.042*sin(i*.36+j)+.046*z
            p=shell(th,z,.009)
            if prev:
                r=.117*(1-i/40)
                line(m,'VeinBark',prev,p,r,r*.86,7)
                if i%7 not in (0,1):line(m,'Seam',shell(pt,z-.314,r*.91),shell(th,z,r*.86),.022,.009,5)
                if i%4==j%4 and i<28:
                    s=1 if (i//4+j)%2 else -1
                    mid=shell(th+s*.077,z+.26,.028)
                    line(m,'VeinBark',p,mid,.062,.047,6)
                    line(m,'Seam',mid,shell(th+s*.181,z+.64,.025),.024,.006,5)
            pt=th;prev=p
        a=q.uniform(6.7,8.05)
        knots=[shell(t+.09,2.77),shell(t+.05,1.31),circle(4.05,t,.46),circle(4.88,t+.085,.27),circle(5.89,t+.139,.21),circle(a,t+.106,-.16)]
        vein(m,knots,.597 if j%2 else .456,4)
        line(m,'Seam',circle(4.27,t,.91),circle(4.95,t+.108,.53),.037,.018,6)
    return m

def palings():
    m=Mesh(32036);q=m.rng
    # Clear aligned gates through both rings. A wider service gap opens into the choir.
    for j in range(264):
        t=j*2*pi/264
        if abs(t-pi/2)<.121:continue
        r=21.4+q.uniform(-.164,.09);h=q.uniform(2.42,3.04)
        a=circle(r,t,-.82);b=circle(r,t,h-.44)
        line(m,q.choice(['SmokeLarch','Pitch','PortTarOak']),a,b,.272,.246,n=8)
        line(m,'WaterOak',b,at(b,z=q.uniform(.393,.619)),.248,.021,8)
        if j%5==1:line(m,'iron',at(b,z=-.088),b,.261,n=8)
        if j%3==0 and abs(t-pi/2)>.184:
            for z in [.66,1.89]:
                stick(m,'SplitAlder',circle(21.148,t-.037,z),circle(21.148,t+.038,z),.154,.174)
    for j in range(216):
        t=j*pi/108;u=t+pi/108
        if abs(t-pi/2)<.092 or (t>5.29 and t<6.085):continue
        p=circle(16.24,t,.01)
        line(m,'iron',p,at(p,z=1.34),.049,.036,7)
        line(m,'gold',at(p,z=1.31),at(p,z=1.52),.079,.004,6)
        for z in [.23,1.18]:line(m,'gold'if z>1 else 'iron',circle(16.24,t,z),circle(16.24,u,z),.051,n=6)
        if j%9==0:
            chip(m,'PortPewter',p,(.504,.44,.56),degrees(t))
            line(m,'PortGreenCopper',p,at(p,z=1.72),.116,.096,9)
            line(m,'gold',at(p,z=1.7),at(p,z=1.934),.142,.02,8)
    for s in [-1,1]:
        p=(s*2.7,21.14,0)
        line(m,'PortTarOak',at(p,z=-.9),at(p,z=3.73),.311,.236,11)
        line(m,'PortGreenCopper',at(p,z=3.66),at(p,z=4.29),.376,.019,11)
        for z in [.51,2.73,3.5]:line(m,'gold',at(p,z=z),at(p,z=z+.14),.319,n=10)
        chip(m,'CapeMarl',p,(1.03,1.03,.82))
    stick(m,'Pitch',(-3.17,21.14,3.19),(3.17,21.14,3.19),.39,.33)
    for i in range(11):
        t=(i+1)*pi/6
        if i==2 or i==10:continue
        x,y,_=circle(18.61,t,0);base=(x,y,.04)
        line(m,'CapeMarl',at(base,z=-.51),at(base,z=.39),.574,.446,9)
        for j in range(3):
            a=circle(.369,2*pi*j/3,.38);b=circle(.686,2*pi*j/3,1.26)
            line(m,'iron',at(base,*a),at(base,*b),.076,n=7)
        line(m,'iron',at(base,z=.754),at(base,z=1.23),.32,.765,16)
        bind(m,'gold',x,y,1.256,.765,.038,16)
        line(m,'PortGlow1',at(base,z=1.218),at(base,z=1.287),.64,.579,13)
        for j in range(9):
            c=at(base,*circle(q.uniform(.08,.51),j*2.01,1.269))
            line(m,'PortGlow0',c,at(c,.098,.039,q.uniform(.164,.579)),.097,.008,6)
    return m

def chantry():
    m=Mesh(42006);q=m.rng
    m.dressed=True
    # A stone octagon becomes an iron spire above a vaulted entry.
    line(m,'PortPewter',(0,0,-1.23),(0,0,.853),5.07,4.87,32)
    line(m,'CapeMarl',(0,0,.81),(0,0,.979),4.859,4.851,32)
    for i in range(6):
        chip(m,'CapeGris',(0,4.79+i*.38,.704-i*.151),(3.55+i*.153,.503,.49),0,.044)
    for j in range(8):
        t=45*j
        def P(x,y,z):return local((x,y,z),(0,0,0),t)
        for i in range(20):
            z=1.179+i*.401
            gap=(1.143 if i<=6 else [.99,.658,.259][i-7] if i<10 else 0)if j==0 else (.371 if 7<=i<=13 else 0)
            for s in (-1,1):
                if gap or i%2==0:
                    splitface(m,P(s*(1.9+gap)*.5,4.245,z),1.915-gap,.67,.398,t)
                else:
                    splitface(m,P(s*1.267,4.245,z),1.277,.68,.407,t)
            if not gap and i%2:splitface(m,P(0,4.245,z),1.291,.693,.404,t)
        if j==0:
            ogive(m,P(0,4.53,3.535),1.304,.652,.348,9,t)
            for s in (-1,1):
                for i in range(6):splitface(m,P(s*1.305,4.393,1.202+i*.42),.355,1.02,.413,t)
        else:
            box(m,'PortGlow0',P(0,4.191,5.159),(.743,.071,2.833),t)
            for y in [3.91,4.621]:
                for s in (-1,0,1):box(m,'iron',P(.33*s,y,5.147),(.079,.141,2.864),t)
                for z in [4.1,5.1,6.1]:box(m,'iron',P(0,y,z),(.753,.132,.069),t)
                ogive(m,P(0,y,6.126),.461,.256,.186,6,t)
        for i in range(17):
            f=i*.037
            chip(m,'PortGalena' if i%4 else 'CapeMarl',P(1.924,4.624-f*.31,1.11+i*.44),(.734,1.282-f,.452),t-22.5,.075)
        for z,r in [(1,.18),(7.99,.243),(8.69,.176)]:
            stick(m,'iron',P(-2.01,4.67,z),P(2.01,4.67,z),r,r)
    profile=[(5.43,8.666),(5.14,9.25),(4.13,10.36),(3.32,11.86),(2.57,13.963),(1.673,17.74),(.715,21.88),(.175,24.47)]
    for i,((r,h),(s,z))in enumerate(zip(profile,profile[1:])):
        for j in range(24):
            a=pi*(j-1.5)/12;b=a+pi/12
            def limb(t,R,H):return circle(R/(1. if j%3==0 else 1.046),t,H)
            A,B=limb(a,r,h),limb(a,s,z)
            m0=(0,0,(h+z)*.5)
            f=1 if (j+1)%3==0 else .956
            facet(m,'PortGalena'if j%3==0 else 'VeinBark',[A,B,circle(f*s,b,z),circle(f*r,b,h)],m0)
            line(m,'iron' if j%3 else 'PortGreenCopper',A,B,.114 if j%3==0 else .046,.041,6)
    for z,r in [(9.3,5.024),(21.89,.71),(24.4,.258)]:bind(m,'gold',0,0,z,r,.067,24)
    line(m,'gold',(0,0,24.29),(0,0,25.39),.139,.017,9)
    # Canon of the Closed Eye. Sunken brass dial on the entry face.
    for y,r,k in [(4.68,1.962,'iron'),(4.84,1.781,'gold'),(4.97,1.615,'PortUmber')]:
        line(m,k,(0,y-.28,7.17),(0,y,7.17),r,n=48)
    ring(m,'gold',(0,500,717),161,6,40,'y')
    for j in range(24):
        t=j*pi/12
        def needle(r):return r*cos(t),5.034,7.17+r*sin(t)
        line(m,'gold',needle(1.153 if j%3==0 else 1.264),needle(1.489),.037,n=6)
    for i in range(-10,10):
        def arc(j):return j*.103,5.086,7+.373*(j*.1)**2
        line(m,'gold',arc(i),arc(i+1),.066,n=8)
        if i%3==0:line(m,'gold',arc(i),at(arc(i),i*.008,0,-.224),.037,.018,6)
    line(m,'gold',(0,5.074,7.04),(0,5.12,8.354),.058,n=9)
    line(m,'PortGreenCopper',(0,5.068,7.373),(0,5.19,7.373),.228,n=15)
    for s in [-1,1]:
        for y in [-1.17,.23,1.63]:
            box(m,'PortTarOak',(s*2.15,y,1.467),(1.762,.489,.119))
            for x in [1.53,2.718]:box(m,'WaterOak',(s*x,y,1.185),(.096,.43,.482))
    chip(m,'CapeMarl',(0,-2.636,1.548),(2.45,.963,1.147))
    for j in range(5):line(m,'PortGlow1',((j-2)*.404,-2.616,2.097),((j-2)*.404,-2.616,2.391+.129*sin(j)),.053,n=7)
    return m
def drift():
    m=Mesh(62012);q=m.rng
    for j in range(39):
        t=q.random()*2*pi
        r=q.uniform(3.82,5.63)
        z=q.uniform(2.87,8.73)
        w=q.uniform(.052,.274)
        chip(m,'Flight',circle(r,t,z),(w,w*1.16,w*1.54),q.uniform(0,123),.53,q.uniform(.42,.93),q.uniform(-.7,.7))
    return m


def paths(data,keys):
    m=Mesh(733522);q=m.rng
    for name in keys:
        rings=data[name]['mesh']
        for i,(a,b) in enumerate(zip(rings,rings[1:])):
            for j in range(7):
                mat=['FenLoam','PortDampStone','Reef','PortLichen','Reef','PortDampStone','FenLoam'][j]
                if name=='aisle' or (name=='pilgrim' and i>=len(rings)-18):
                    mat='PortPewter'if 1<=j<=5 else 'FenLoam'
                panel(m,mat,a[j],a[j+1],b[j+1],b[j])
            if name in ['croft','bees','pilgrim'] and i%3==0:
                s=q.choice([1,6]);r=q.uniform(.092,.226)
                chip(m,q.choice(wet),at(a[s],z=-.043),(r,r*1.411,r*.719),q.uniform(0,170),.247)
    return m
def yardseal(data):
    m=paths(data,['pilgrim','aisle']);q=m.rng
    # Raised round apron and thin retaining edge under the braziers.
    line(m,'FenLoam',(0,0,-.44),(0,0,.053),22.01,21.46,92)
    for i in range(94):
        a,b=i*2*pi/94,(i+1)*2*pi/94
        if abs(a-pi/2)<.153 or 5.276<a<6.178:continue
        for r in [16.041,16.969]:
            chip(m,q.choice(['Reef','PortDampStone','PortCinder']),circle(r,(a+b)*.5,.047),(1.138,.934,.174),degrees((a+b)*.5)+90,.12)
    # Brass-banded milestones at the junction, a turn, and the final ascent.
    for i in (27,246,435,698,806):
        p=data['pilgrim']['mesh'][i][7]
        line(m,'WaterOak',at(p,z=-.62),at(p,z=1.94),.148,.121,n=9)
        for z in [.74,1.52,1.86]:line(m,'gold',at(p,z=z),at(p,z=z+.115),.153,n=9)
        line(m,'PortGreenCopper',at(p,z=1.983),at(p,z=2.257),.168,.017,n=9)
    return m
def drywall(data):
    m=Mesh(63461);q=m.rng
    for i,(x,y,z) in enumerate(data['wall']):
        if 40<=i<45:continue
        v=degrees(atan2(.5*cos(i*.1),1.12))
        for j in range(6):
            w=q.uniform(.342,.83)
            for a,f in [(-.56+.5*w,w),(.5*w,1.12-w)]:
                p=local((a+(.097 if j%2 else -.054),q.uniform(-.041,.041),-.205+j*.236),(x,y,z),v)
                chip(m,q.choice(['CapeGris','Reef','PortLichen','CapeMarl']),p,(f+.078,.81-.067*j,.284),v+q.uniform(-5,5),.251,tilt=q.uniform(-.181,.14))
        if i%4==0 or i in [39,45]:
            line(m,'WaterOak',(x,y,z-.43),(x+.064,y,z+1.34),.097,.071,n=7)
            line(m,'gold',(x+.059,y,z+1.144),(x+.062,y,z+1.246),.102,n=7)
        if i in (21,34,58,77):
            vein(m,[(x-.82,y+.93,z-.67),(x-.41,y+.52,z+.237),(x-.09,y+.325,z+.979),(x+.29,y-.077,z+1.058),(x+.646,y-.513,z+.578),(x+1.24,y-1.719,z-.6)],.151,3)
    return m
def well(data):
    m=paths(data,['croft','bees']);q=m.rng
    # A protected water supply at the end of the field track, with a timber sweep.
    z=data['croft']['path'][-1][2]
    c=(22,25,z)
    line(m,'PortPewter',at(c,z=-2.24),c,3.54,3.226,n=20)
    for j in range(5):
        for i in range(13):
            a=(i+.5*(j%2))*2*pi/13
            chip(m,q.choice(['CapeMarl','Reef','CapeGris']),at(c,*circle(1.11,a,j*.243+.119)),(.706,.414,.249),degrees(a)+90,.134)
    line(m,'Bluestone',at(c,z=.091),at(c,z=.324),.984,.984,24)
    for s in (-1,1):
        a=at(c,1.452*s,0)
        line(m,'PortShipwood',a,at(a,z=3.176),.144,.12,8)
        for z1 in [.472,2.139,2.866]:line(m,'iron',at(a,z=z1),at(a,z=z1+.096),.156,n=9)
        for i in range(19):
            x=(i-9)*.209
            stick(m,q.choice(['WaxShakes','SmokeLarch','LichenTiles']),at(c,x,0,3.584),at(c,x,1.661*s,2.585),.214,.126)
    line(m,'PortTarOak',at(c,-1.92,0,1.983),at(c,1.927,0,1.983),.156,n=11)
    line(m,'PortDun',at(c,-.44,0,1.983),at(c,.44,0,1.983),.217,n=14)
    line(m,'PortDun',at(c,.116,.12,1.972),at(c,.116,.12,.537),.027,n=6)
    stick(m,'iron',at(c,1.86,0,1.98),at(c,1.86,.41,1.73),.077)
    line(m,'WaterOak',at(c,1.86,.41,1.73),at(c,2.26,.41,1.73),.051,n=7)
    line(m,'Pitch',at(c,.116,.12,.317),at(c,.116,.12,.683),.182,.232,11)
    return m

