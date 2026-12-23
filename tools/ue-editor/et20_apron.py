"""Form rolled flank sheets above sprung axles without cutting openings through the deck."""
from math import sin,cos,pi
def rolled(m,a,b,d):
    # Tangent to the side at 240, turns underneath to a return flange at 77 cm.
    curve=[(897,331),(897,241)]+[(740+157*cos(i*pi/20),241-164*sin(i*pi/20)) for i in range(1,11)]
    curve+=[(714,77),(714,110),(751,110),(814,163),(844,206),(865,265),(869,331)]
    for j in range(len(curve)):
        y,z=curve[j-1]
        q,h=curve[j]
        pts=[(a,d*y,z),(a,d*q,h),(b,d*q,h),(b,d*y,z)]
        if j==0:pts.reverse()
        elif j>=13:pts.reverse()
        m.face('iron' if j not in (4,9) else 'coal',pts,(a,0,180) if j<=12 and j else (a,d*1010,194))
        m.face('iron',list(reversed(pts)))
    for p in (a,b):
        for j in range(1,12):
            q,h=curve[j-1]
            y,z=curve[j]
            m.face('iron',[(p,714*d,331),(p,d*q,h),(p,d*y,z)],((a+b)*.5,0,0))
    for j in (3,7):
        y,z=curve[j]
        m.tube('copper',(a,y*d,z),(b,y*d,z),5,5,7)
    for i in range(max(1,round((b-a)/339))):
        x=a+(b-a)*(i+.5)/max(1,round((b-a)/339))
        for (y,z),(q,h) in zip(curve[:9],curve[1:10]):
            m.tube('iron',(x,y*d,z),(x,q*d,h),9,9,6)
        for j in (1,5,8):
            y,z=curve[j]
            m.tube('gold',(x,d*y,z),(x,d*(y+13),z-3),6,6,6)
def well_cover(m,x,d,engine):
    # The inner cap and rear curtain form a closed box over the wheel recess.
    z=394 if engine else 268
    w=820
    m.box('iron',(x,d*627,z-6),(w+10,486,15))
    m.box('coal',(x,d*866,(z+348)*.5),(w,41,abs(348-z)+24))
    for k in (-1,1):
        m.box('iron',(x+k*398,d*643,(z+85)*.5),(32,520,z-75))
    m.box('dark',(x,d*397,(z+79)*.5),(w,24,z-77))
    for i in range(-3,4):
        m.box('iron',(x+i*115,d*630,z+11),(110,467,11))
        for y in (433,794):
            m.tube('gold',(x+115*i,d*y,z+17),(x+115*i,d*y,z+20),5,5,6)
    # Continuous arch across each wheel pair, with a riveted cast rim.
    h=299 if engine else 238
    points=[(x-410,87),(x-375,87)]
    for i in range(10):
        a=(i/9)*pi*.5
        points.append((x-181-187*cos(a),103+(h-103)*sin(a)))
    points+= [(2*x-a,z) for a,z in reversed(points)]
    for i,((a,l),(b,r)) in enumerate(zip(points,points[1:])):
        for y in (882,905):
            m.face('iron',[(a,d*y,l),(b,d*y,r),(b,d*y,331),(a,d*y,331)],(x,d*892,233))
        m.face('iron',[(a,d*805,l),(b,d*805,r),(b,d*905,r),(a,d*905,l)],(x,d*819,378))
        m.tube('copper',(a,d*907,l),(b,d*907,r),11,11,8)
        m.tube('gold',(a,d*915,l),(b,d*915,r),4,4,7)
        if i%2==0:
            m.tube('gold',(a,d*902,l+23),(a,d*919,l+23),6,6,7)
    for j in range(9):m.tube('gold',(x-348+j*87,d*900,318),(x-348+j*87,d*913,318),6,6,6)
