from plan_w06_clear import *
import shapely as g
import numpy as np
from shapely.affinity import translate,rotate

def borders(live,zone,paths,hold,beds,places):
    shapes=[];portals=[];stone=[];noedge=[];props={};outlines=[]
    wings=read('clear_wings')
    for k,b in places.items():
        p,t,lo,hi,n=live[k][:5]
        x,y=site(p)
        def local(shape):return translate(rotate(shape,t,origin=(0,0)),x,y)
        if loose(k):
            noedge.append(b.buffer(.2))
            if 'PortYard'in n and zone.contains(b) and abs(height('harbour',x,y)-p[2])<5 and max(abs(height('harbour',u,v)-p[2])for u,v in b.exterior.coords)<3.5:
                props[k]=[int(n[-1]),p]
            continue
        if k.startswith('W06_Yard_'):
            noedge.append(local(box(0,-1.45,4.6,1.45)))
            stone.append(local(box(.36,-2.62,3.21,-1.32) if int(n[-1])%2 else box(.36,1.32,3.21,2.62)))
            continue
        if k.startswith('W06_Planter'):
            stone.append(local(box(-2.51,-.89,2.51,.89).buffer(.24)))
            continue
        if k.startswith('W06_UpperStreet'):
            stone.append(b.buffer(-1.1))
            continue
        if k not in town:continue
        if 'Rookery'in n:
            i=int(n.split('Rookery')[-1].replace('Fit','').split('_')[-1])
            a,d=[(3.2,2.34),(3.9,3.02),(4.44,3.55)][i//4]
            base=box(-a,-d,a,d)
            portals.append(local(box(a-.42,-1.27,a+1.5,1.27)))
            if k in wings:
                _,_,s,span,legs=wings[k]
                for h,L in legs:
                    base=base.union(box(h*(a-span/100),s*(d-.3),h*a,s*(d+L/100)))
                    X=h*(a-span/100);Y=s*(d+L/200)
                    portals.append(local(box(X-.64,Y-1.1,X+.64,Y+1.1)))
                if len(legs)==2:portals.append(local(box(-1.1,s*d-.58,1.1,s*d+.58)))
        elif k.startswith('W06_Infill'):
            i=int(n[-1]);a=[344,322,369,338,365,333,349,354][i]/100;d=[391,424,385,413,401,419,383,409][i]/100
            base=box(-a,-d,a,d);portals.append(local(box(-1.39,d-.65,1.39,d+3)))
        elif 'HeadLight' in n:
            base=Point(0,0).buffer(4.28,quad_segs=7);portals.append(local(box(3,-1.5,6,1.5)))
        elif k=='W06_AdventurersHall':
            base=box(-21,-16.1,21,16.1).union(box(-5.6,15,5.6,17.825)).union(box(-5.16,17.6,5.16,24.24))
            portals.append(local(box(-5.88,23.5,5.88,26.5)))
        elif k.startswith('W06_Merchant'):
            a,d=-lo[0]/100-.57,-lo[1]/100-.54
            base=box(-a,-d,a,d);portals.append(local(box(-2.2,d-.5,2.2,d+4)))
        elif k.startswith('L1_'):
            a,d=-lo[0]/100-.45,-lo[1]/100-.53
            base=box(-a,-d,a,d)
            portals.extend([local(box(a-1,-1.88,a+4,1.88)),local(box(-1.6,d-.7,1.6,d+2))])
        else:continue
        shapes.append(local(base))
    for x,y,z,t in beds:
        stone.append(translate(rotate(box(-1.55,-.45,1.55,.45).buffer(.50,quad_segs=4),t,origin=(0,0)),x,y))
    def combine(parts):return g.union_all(parts,grid_size=.01)
    footprints=combine(shapes)
    pots=combine(stone)
    # Keep the original PCG seeds of the undisturbed hillside beyond the lots.
    import struct
    clear=combine([footprints,paths,hold,pots])
    mask=read('foothill')
    for k,radius in [('Conifers',4.4),('Thorn',1.65)]:
        avoid=clear.buffer(radius)
        prepare(avoid)
        pts=struct.iter_unpack('<ffff',(src/(k+'.scroll')).read_bytes())
        omitted=[j for j,p in enumerate(pts) if avoid.intersects(Point(site(p)))]
        mask[k].update(omit=omitted,count=mask[k]['count']-len(omitted))
    (src/'civicplants.json').write_text(json.dumps(mask))
    base=zone.difference(combine([footprints.buffer(-.42),pots.buffer(-.65),hold]))
    # Add a granite plinth in the same bond to any waterfront props just beyond the land mask.
    for k,b in places.items():
        if not loose(k) or k in props or 'PortYard'not in live[k][4]:continue
        p=live[k][0];x,y=site(p)
        if zone.distance(b)<3 and hypot(x,y)>184 and max(abs(height('harbour',u,v)-p[2])for u,v in b.exterior.coords)<3.5:
            props[k]=[int(live[k][4][-1]),p]
            base=base.union(b.buffer(.5).difference(hold))
    cut=combine([hold.buffer(.36),*portals,*noedge])
    edges=[]
    for typ,poly,dist in [('outer',zone,-.13),('house',footprints,.19),('bed',pots,.14)]:
        path=poly.buffer(dist,join_style='mitre',mitre_limit=2).boundary
        if typ!='outer':path=path.intersection(zone)
        path=path.difference(cut).simplify(.026)
        if typ=='outer':path=path.difference(paths.buffer(.22))
        for seg in g.get_parts(path):
            if seg.length<.28:continue
            for (x,y),(X,Y) in zip(seg.coords,list(seg.coords)[1:]):
                L=hypot(X-x,Y-y)
                if L<.09:continue
                N=max(1,round(L/(1.3 if typ=='outer' else 1.09)))
                def pt(j):
                    u=x+(X-x)*j/N;v=y+(Y-y)*j/N
                    return (100*u,100*v,height('harbour',u,v))
                for j in range(N):
                    a,b=pt(j),pt(j+1)
                    if min(a[2],b[2])<-4250 or abs(a[2]-b[2])>31:continue
                    edges.append([typ,a,b])
    print('edging',Counter(k for k,a,b in edges),'props',len(props))
    for k,data in [('clear_kerbs',edges),('clear_props',props)]:
        (src/(k+'.json')).write_text(json.dumps(data))
    return base
