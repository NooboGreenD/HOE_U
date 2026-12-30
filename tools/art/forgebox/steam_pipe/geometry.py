from math import sin,cos,pi
from mathutils import Matrix as M
kit=b.data.collections.new('Export sources');sc.collection.children.link(kit)
I=M.Identity(3);X=M.Rotation(pi/2,3,'Y');Y=M.Rotation(-pi/2,3,'X')
def sweep(rows,k,N=48,closed=True):
 i=len(vs);L=len(rows);d=0
 for c,A,B,r in rows:
  vs.extend(tuple(V(c)+r*(V(A)*cos(2*pi*j/N)+V(B)*sin(2*pi*j/N))) for j in range(N))
 for u in range(L if closed else L-1):
  w=(u+1)%L;D=d+math.hypot((V(rows[w][0])-V(rows[u][0])).length,rows[w][3]-rows[u][3])
  for j in range(N):
   a=i+N*u+j;b0=i+N*u+(j+1)%N
   fs.append([a,b0,i+N*w+(j+1)%N,i+N*w+j]);ms.append(k)
   axes.append([(j/N,d),((j+1)/N,d),((j+1)/N,D),(j/N,D)])
  d=D
def turn(prof,k,c=(0,0,0),R=I,N=48):
 sweep([(V(c)+R@V((0,0,z)),R.col[0],R.col[1],r) for z,r in prof],k,N)
def band(z,Z,r,R,k='Steel',c=(0,0,0),rot=I,N=48,e=.002):
 e=min(e,(R-r)*.29,(Z-z)*.25)
 turn([(z,R-e),(z+e,R),(Z-e,R),(Z,R-e),(Z,r),(z,r)],k,c,rot,N)
def bolt(c,R=I,s=1):
 if fine:
  band(0,.004*s,.009*s,.026*s,'Bright',c,R,16,.00055)
  band(.004*s,.018*s,.01*s,.023*s,'Steel',c,R,6,.001)
  band(.004*s,.023*s,.00015,.01*s,'Bright',c,R,12,.0006)
def save(name,origin,places):
 me=b.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
 keys=list(dict.fromkeys(ms))
 for key in keys:me.materials.append(mats[key])
 uv=me.uv_layers.new()
 for f,key,a in zip(me.polygons,ms,axes):
  f.material_index=keys.index(key)
  if len(a)==4:
   f.use_smooth=True
   for i,st in zip(f.loop_indices,a):uv.data[i].uv=st
  else:
   d=max(range(3),key=lambda j:abs(f.normal[j]))
   for i in f.loop_indices:
    p=me.vertices[me.loops[i].vertex_index].co;uv.data[i].uv=(p[(d+1)%3],p[(d+2)%3])
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 for edge in bm.edges:
  if edge.calc_face_angle(0)>.57:edge.smooth=False
 bm.to_mesh(me);bm.free()
 o=b.data.objects.new(name,me);kit.objects.link(o);o.hide_render=True;o.hide_set(True)
 manifest[name]=dict(materials=keys,size_m=[round(max(p[i] for p in vs)-min(p[i] for p in vs),6) for i in range(3)],origin=origin,instances_xyz_m_rotXYZ_deg=places)
 for x,y,z,rx,ry,rz in places:
  t=b.data.objects.new('Demo_'+name,me);sc.collection.objects.link(t);t.location=x,y,z;t.rotation_euler=[math.radians(a) for a in (rx,ry,rz)]
def along(x):return [x,0,1.1,0,90,0]
def across(y):return [3.15,y,1.1,-90,0,0]
start()
turn([(-1.5+i*.1,.30) for i in range(31)]+[(1.5-i*.1,.274) for i in range(31)],'Copper')
save('PipeBody','center Z +/-1.5',[along(-2.5),along(.5),across(3.85)])
start()
band(-.004,.004,.3,.374,'Seal')
for s in [-1,1]:
 z,Z=sorted([.004*s,.027*s]);band(z,Z,.3,.38,'Steel',e=.003)
 for j in range(12):
  a=j*pi/6
  bolt((.342*cos(a),.342*sin(a),.027*s),I if s==1 else M.Rotation(pi,3,'Y'))
 band(*sorted([.027*s,.045*s]),.30,.313,'Brass')
save('Flange','center bore 0.60 m',[along(x) for x in (-4,-1,2)]+[across(y) for y in (1.15,2.35,5.35)])
start()
path=[((0,0,z),(1,0,0),(0,1,0)) for z in [0,.1]]
for j in range(25):
 a=j*pi/48;path.append(((.95*(1-cos(a)),0,.2+.95*sin(a)),(cos(a),0,-sin(a)),(0,1,0)))
path.extend([((x,0,1.15),(0,0,-1),(0,1,0)) for x in [1.05,1.15]])
sweep([(*p,.30) for p in path]+[(*p,.274) for p in path[::-1]],'Copper')
save('Elbow90','inlet +Z, outlet (1.15,0,1.15) tangent +X',[[2,0,1.1,90,0,90]])
start()
prof=[(-.6,.30),(-.49,.30),(-.46,.325),(-.39,.325),(-.35,.31),(-.22,.379),(0,.415),(.22,.379),(.35,.31),(.39,.325),(.46,.325),(.49,.30),(.6,.30),(.6,.274),(-.6,.274)]
turn(prof,'Steel',R=Y)
for y in [-.425,.425]:band(y-.017,y+.017,.325,.335,'Brass',rot=Y)
band(.319,.482,.118,.218,'Steel')
band(.482,.54,.064,.239,'Brass')
for i in range(10):bolt((.198*cos(i*pi/5),.198*sin(i*pi/5),.54))
turn([(.54,.154),(.571,.154),(.593,.111),(.683,.085),(.691,.073),(.691,.039),(.54,.039)],'Steel')
band(.691,.733,.039,.092,'Brass',N=8)
save('Valve','line +Y, stem +Z',[[3.15,1.75,1.1,0,0,0]])
start()
band(-.39,0,.001,.038,'Bright')
for j in range(8):band(-.176+j*.018,-.168+j*.018,.038,.042,'Steel',N=20)
save('Stem','top Z, rotation Z',[[3.15,1.75,2.03,0,0,0]])
start()
turn([(.027*sin(j*pi/8),.296+.027*cos(j*pi/8)) for j in range(16)],'Steel',N=64)
band(-.059,.028,.038,.072,'Brass')
for j in range(6):
 R=M.Rotation(j*pi/3,3,'Z')@X
 band(.066,.277,.0001,.016,'Steel',rot=R,N=12)
band(.028,.052,.0001,.043,'Bright',N=6)
save('Handwheel','center rotation +Z',[[3.15,1.75,2.002,0,0,0]])
def supports(z):return [[x,0,z,0,0,0] for x in [-3.32,-.37,1.51]]+[[3.15,y,z,0,0,90] for y in [2.91,4.81]]
start()
band(-.082,.082,.30,.326,'Steel',rot=X)
for dx in [-.061,.061]:band(dx-.009,dx+.009,.326,.334,'Brass',rot=X)
for s in [-1,1]:
 box(0,.37*s,0,.156,.098,.054)
 bolt((0,s*.377,.027),I,1.24)
box(0,0,-.335,.11,.14,.030)
box(0,0,-.372,.264,.344,.044)
for x in [-.091,.091]:
 for y in [-.125,.125]:bolt((x,y,-.35))
save('Bracket','pipe axis +X, base -0.394',supports(1.1))
start()
box(0,0,.024,.432,.492,.048)
for x in [-.159,.159]:
 for y in [-.189,.189]:bolt((x,y,.048),I,1.38)
box(0,0,.684,.264,.344,.044)
for s in [-1,1]:box(0,s*.093,.355,.183,.022,.614)
box(0,0,.355,.025,.164,.614)
save('Stand','foot at Z0, top .706',supports(0))
exec((folder.parent/'view.py').read_text(encoding='utf-8-sig'))
