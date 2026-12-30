from pathlib import Path
D=Path(__file__).parent
exec((D.parent/'block008/build.py').read_text(encoding='utf-8-sig').split('origin_x,origin_y')[0].replace("v/'B01'","v/'B04'"))
original=Grain.face
Grain.face=lambda self,k,*a,**kw:original(self,'Cut'if k=='Ochre'else k,*a,**kw)
def rail(a,c,n=8):
 for j in range(n+1):
    x,y,z=[u+(w-u)*j/n for u,w in zip(a,c)]
    t=.095 if j in (0,n)else .045
    b('Oak',x,y,z+.48,t,t,1.02)
 for h in (.18,.94):bar('Beam',(a[0],a[1],a[2]+h),(c[0],c[1],c[2]+h),.083)
def dining(x,y,z):
 for j in [-1,0,1]:b('Cut',x,y+j*.21,z+.776,1.17,.205,.068)
 for i in [-1,1]:
    b('Oak',x+.81*i,y,z+.45,.35,.64,.088)
    for j in [-1,1]:
        b('Beam',x+.81*i,y+.22*j,z+.215,.18,.09,.43)
        b('Beam',x+.48*i,y+.23*j,z+.38,.08,.08,.76)
    rod('Flax',(x+.33*i,y,z+.81),(x+.33*i,y,z+.86),.107,.145,14)
    rod('Glaze',(x+.16*i,y+.18*i,z+.81),(x+.16*i,y+.18*i,z+.94),.055,.052)
 b('Wool',x,y,z+.815,.23,.652,.01)
 for j in [-1,1]:b('Wool',x,y+.32*j,z+.718,.23,.012,.2)
def split(x,l,r,a,c,z,h,turn=False):
 def part(k,p,q,u,v,w):
    if turn:slab(k,p,q,x-w,x+w,z+u,z+v)
    else:slab(k,x-w,x+w,p,q,z+u,z+v)
 part('Lime',l,a,0,h,.04);part('Lime',c,r,0,h,.04);part('Lime',a,c,2.18,h,.04)
 for t in (a,c):part('Oak',t-.046,t+.046,0,2.2,.068)
 part('Beam',a-.12,c+.12,2.14,2.26,.08)
def make(i):
 global m
 m=Grain(i)
 A=i==134;s=B[i][3];g=(.08 if A else .067)*s-.04
 floors=[0,3.24*s,6.56*s]if A else [0,3.22]
 w,d=(3.33*s,4.19*s)if A else (4.26*s,4.78*s)
 e=9.14 if A else 5.745
 peak=13.38 if A else 7.34
 x,r,t=(-2.03,.73,1.97)if A else (2.76,.75,2.34)
 cx,cy=(2.61,1.64)if A else (-3.13,1.37)
 slab('Paver',-w,w,-d,d,-1.55,-.03)
 slab('Paver',-1.11,1.11,d-.01,4.78*s,-.6,0)
 if A:
    slab('Paver',-1,1,-4.88,-d,-1,0)
    for j in range(3):slab('Paver',-1,1,-5.22-j*.34,-4.88-j*.34,-1,-.158*(j+1))
 for j,z in enumerate(floors):
    W=w+(.113*j if A else 0);F=d+(.121*j if A else 0)
    top=(floors+[e])[j+1];h=top-z
    for a,c,l,u in ([(-W,W,-F,F)]if not j else [(-W,W,-F,-t),(-W,W,t,F),(-W,x-r,-t,t),(x+r,W,-t,t)]):
        slab('Beam',a,c,l,u,z-.17,z-.036)
        n=ceil((u-l)/.23)
        for k in range(n):slab('Oak'if k%5 else 'Cut',a,c,l+k*(u-l)/n+.001,l+(k+1)*(u-l)/n,z-.04,z)
    for sign in (-1,1):
        X=sign*(W-.09);Y=sign*F
        b('Lime',X,0,z+h/2,.18,2*F,h)
        for v1 in (-.72,0,.72):b('Beam',sign*W,F*v1,z+h/2,.14,.18,h)
        for ht in (z,top-.12):b('Beam',sign*W,0,ht,.21,2*F,.18)
        for side in (-1,1):
            b('Beam',side*(W-.06),Y,z+h/2,.2,.24,h)
            b('Oak',side*(1.07 if A else 1.41),Y,z+h/2,.16,.17,h)
            bar('Oak',(side*(W-.12),Y,z+.16),(side*(W-.72),Y,z+1.26),.145)
        b('Beam',0,Y,top-.114,2*W+.24,.26,.208)
        b('Oak',0,Y,z-.055,2*W+.21,.21,.093)
        # no raised sill in doorway
        windows=[-1.92,1.92]if A else [-2.46,2.46]
        door=(sign==1 and(j==0 or A and j==1))or(A and sign<0 and j==0)
        openings=[(q-.55,q+.55,.97,2.04)for q in windows]
        if door:
            a=.87 if A else .99
            openings.append((-a,a,0,2.38))
            for q in (-a,a):b('Oak',q,Y-sign*.08,z+1.19,.115,.34,2.38)
            b('Beam',0,Y,z+2.434,a*2+.34,.41,.13)
        left=-W
        def wall(a,c,l,u):slab('Lime',a,c,min(Y,Y-sign*.18),max(Y,Y-sign*.18),z+l,z+u)
        for a,c,l,u in sorted(openings):
            wall(left,a,0,h);wall(a,c,0,l);wall(a,c,u,h);left=c
            if l:pane(m,(a+c)/2,Y+sign*.012,z+(u+l)/2,u-l,c-a,90*sign)
        wall(left,W,0,h)
    if j<len(floors)-1:
        for k in range(18):
            y=t-(k+.5)*t/9;zz=z+h*(k+1)/19
            b('Oak',x,y,zz-.102,r*2,t/9,.204)
            b('Cut',x,y+t/18,zz-.023,r*2,.048,.045)
        for side in [-1,1]:
            q=x+side*(r-.04)
            bar('Beam',(q,t,z-.08),(q,-t,top-.17),.16)
            rail((q,t,z+.12),(q,-t,top),18)
    if j:
        if j==len(floors)-1:
            for q in (x-r+.04,x+r-.04):rail((q,-t,z),(q,t,z),16)
            rail((x-r,t,z),(x+r,t,z))
        else:
            for q in (x-r+.04,x+r-.04):
                rail((q,-t,z),(q,t,z),16)
    if A and j:
        split(-.275,-F,2.27,-.55,.88,z,h)
        b('Lime',1.47,2.27,z+h/2,3.55,.09,h)
        dining(.97,1.63,z)
    if not A:
        if not j:
            split(2.21,-W,1.88,-1.56,-.06,z,h,True)
            b('Lime',1.88,-1.05,z+h/2,.116,6.52,h)
        else:split(1.88,-F,F,-3.93,-2.49,z,h)
        dining(.55,1.39,z)
    if A and not j:
        dining(1.48,-1.56,z)
        library(m,251,29,0)
    if j or not A:
        b('Paver',cx,cy,z+.5,.71,.74,1)
        b('Pewter',cx,cy,z+1.025,.78,.8,.07)
        b('Beam',cx,cy-.382,z+.48,.46,.046,.53)
        for l in range(4):b('Pewter',cx-.15+l*.1,cy-.416,z+.48,.028,.052,.5)
        rod('Pewter',(cx,cy,z+1.05),(cx,cy,top),.132)
        rod('Glaze',(cx+.23,cy-.2,z+1.06),(cx+.23,cy-.2,z+1.28),.103,.14)
    for q in [-1,1]:
        b('Beam',q*W,0,z+.46,.22,2*F,.09)
 if A:
    z=floors[1];b('Oak',0,4.79,z-.09,5.49,1.55,.18)
    rail((-2.69,5.51,z),(2.69,5.51,z),23)
    for q in (-2.69,2.69):
        rail((q,4.13,z),(q,5.51,z))
        bar('Beam',(q,3.94,z-1.17),(q,5.29,z-.15),.17)
 b('Beam',0,0,e-.048,2*W,2*F,.102)
 U,V=(W,F)if A else (F,W)
 def pt(x,y,z):return (x,y,z)if A else (y,x,z)
 for side in (-1,1):
    facet(m,'Lime',[pt(-U,V*side,e),pt(U,V*side,e),pt(0,V*side,peak)],(0,0,e))
    for k in range(-3,4):
        h=(peak-e)*(1-abs(k)/4)
        b('Oak',*pt(k*U/4,V*side,e+h/2),.14,.14,h)
    for p in [-1,1]:bar('Beam',pt(0,V*side,peak),pt(p*U,V*side,e),.16)
    n=21
    for l in range(n):
        def row(j,q):return pt(side*(U+.36)*j/n,q*(V+.32),peak-(peak-e+.13)*j/n)

        facet(m,'Slate',[row(l,-1),row(l,1),row(l+1,1),row(l+1,-1)],(0,0,e-1))
        bar('Beam',row(l+1,-1),row(l+1,1),.043)
    bar('Oak',row(n,-1),row(n,1),.18)
 bar('Beam',pt(0,-V-.37,peak),pt(0,V+.37,peak),.15)
 chimney=11.77 if A else 7.83
 slab('Paver',cx-.255,cx+.255,cy-.25,cy+.25,e-.04,chimney)
 for q in (0,.16):b('Slate',cx,cy,chimney-q,.63,.64,.09)
 for q in (-1,1):
    b('Straw',q*1.215,d+.25,2.04,.163,.16,.31)
    for a in [-1,1]:b('Pewter',q*1.215,d+.25,2.04+a*.17,.23,.23,.053)
    bar('Beam',(q*1.215,d,2.28),(q*1.215,d+.34,2.28),.077)
 for p,n,sh,tr in m.parts.values():
    for idx,(a,c,o)in enumerate(p):p[idx]=[a/s,c/s,(o+100*(g+.04))/s]
 save('Home'+str(i))
for i in map(int,sys.argv[1:] or [134,135]):make(i)
