from pathlib import Path
import bpy,json,gzip,runpy
D=Path(__file__).parent
exec((D/'shell.py').read_text(encoding='utf-8-sig').split('def facewall')[0])
def combine(raw,new):
 for k,r in new.items():
    p,n,s,t,u=raw.setdefault(k,[[],[],[],[],[]]);a=len(p)
    p.extend(r[0]);n.extend(r[1]);s.extend(r[2]);t.extend([[a+i for i in f]for f in r[3]]);u.extend(r[4])
def mesh():return {k:[*p,m.uv[k]]for k,p in m.parts.items()}
def save(n,r):
 runpy.run_path(str(D.parent/'trade/repair_uv.py'))['repair'](r,False)
 with gzip.open(D/(n+'C.json.gz'),'wt')as h:json.dump(r,h,separators=(',',':'))
 print(n,sum(len(a[3])for a in r.values()))
rng=random.Random(78)
for t in [-1,1]:
 for j in range(25):
    left=-11.602
    for i in range(76):
        dx=min(6.898-left,rng.uniform(.229,.289) if i or j%2 else .143)
        if dx<.03:break
        u=(j+.5)/25
        y=-.89+t*(6.598*(1-u)+rng.uniform(-.009,.009))
        z=E+.031+u*3.806+rng.uniform(.063,.078)
        box(m,rng.choice(['Slate']*7+['Beam']*4+['Oak']),(left+dx*.5,y,z),(.315,dx-.004,.044),90,-t*27.3)
        left+=dx
for xa,xb,z1,z2,n in [(-9.468,-2.576,1.693,4.061,4),(-9.453,2.211,5.167,8.091,8),(-8.626,-4.695,9.218,11.072,4),(-.415,3.516,9.218,11.072,4)]:
 w=(xb-xa)/n
 for j in range(n):
    x=xa+j*w
    a=x+.045;c=x+w-.045;cx=(a+c)*.5
    for slope in [-1.34,1.34]:
        for q in range(-5,17):
            offset=z1+q*.449
            ab=sorted([(z1-offset)/slope+cx,(z2-offset)/slope+cx])
            x0=max(a,ab[0]);x1=min(c,ab[1])
            if x1-x0>.012:bar('Beam',(x0,F-.017,offset+slope*(x0-cx)),(x1,F-.017,offset+slope*(x1-cx)),.026,.018)
raw=mesh();combine(raw,json.load(gzip.open(D/'TrimB.json.gz')));save('Trim',raw)
m=Grain(1709)
for x in [2.694,3.525]:
 rod('Pewter',(x,5.724,2.93),(x,5.724,2.808),.018)
 rod('gold',(x,5.672,2.818),(x,5.789,2.818),.016)
for x in (2.652,3.577):bar('Pewter',(x,5.7,1.979),(x,5.7,1.864),.026)
raw=mesh()
old=json.load(gzip.open(D/'Title.json.gz'))
idx={k:[0,0]for k in old}
for item in json.loads((D/'models.json').read_text()):
 if item['collection']!='Title':continue
 k=item['material'];a,b0=idx[k];p,n,s,t,u=old[k]
 e=a+item['vertices'];f=b0+item['triangles'];idx[k]=[e,f]
 if item['name'].split('.')[0] in ('Bracket','Support','Cantilever','Notice','Letter','Link'):
    ids=[i for tri in t[b0:f] for i in tri]
    combine(raw,{k:[[p[i]for i in ids],[n[i]for i in ids],[s[i]for i in ids],[[i,i+1,i+2]for i in range(0,len(ids),3)],[u[i]for i in ids]]})
for name,X in [('Sale',2.694),('Blank',3.525)]:
 o=bpy.data.objects['SM_W04_G01_'+name];me=o.data;me.calc_loop_triangles()
 for tri in me.loop_triangles:
    k=dict(Brass='gold',Iron='Pewter',Oak='Oak',Ink='Beam',Oxblood='Wine',Vellum='Flax')[me.materials[tri.material_index].name]
    p,n,s,t,uv=raw.setdefault(k,[[],[],[],[],[]]);a=len(p)
    for i in tri.loops:
        x,y,z=me.vertices[me.loops[i].vertex_index].co
        p.append([100*X+x*130,572.4-y*130,281.8+z*130])
        xx,yy,zz=me.corner_normals[i].vector;n.append([xx,-yy,zz]);s.append(.96);uv.append(list(me.uv_layers.active.data[i].uv))
    t.append([a,a+1,a+2])
save('Title',raw)
