H=.0354
def rail(name,path,a,d,parent=None,blade=0,styles='main'):
 profile=[(-H,.066),(H,.066),(H,.155),(-H,.155)] if draft else [(-.0354,.066),(.0354,.066),(.0354,.075),(.009,.082),(.009,.125),(.0354,.134),(.0354,.152),(.0324,.155),(-.0324,.155),(-.0354,.152),(-.0354,.134),(-.009,.125),(-.009,.082),(-.0354,.075)]
 vs=[];fs=[];n=len(profile);N=max(1,ceil((d-a)/(.055 if blade else .159))) if path or blade else 1
 for j in range(N+1):
  u=a+(d-a)*j/N
  x,y,t=path(u) if path else (u,0,0)
  for q,z in profile:
   if blade:
    limit=outer(1,u,-H)[1]-.0004 if blade==1 else -.425+H+.0004
    if blade==1:q=-H+(q+H)*min(1,max(.002,(limit-y+H)/(2*H)))
    else:q=H-(H-q)*min(1,max(.002,(y+H-limit)/(2*H)))
   cut=0
   if ((name=='Transfer rail' and j in [0,N]) or (name=='Closure' and j==N) or (name=='Exit rail' and j==0)):
    cut=(sqrt(span*span-q*q)-span)*(1 if x>cross else -1)
   vs.append((x-q*sin(t)+cut*cos(t),y+q*cos(t)+cut*sin(t),z))
  if j:
   for i in range(n):
    k=(j-1)*n+i;l=(j-1)*n+(i+1)%n;fs.append((k,l,l+n,k+n))
 fs+=[tuple(reversed(range(n))),tuple(range(N*n,(N+1)*n))]
 origin=V(parent.location) if parent else V((vs[0][0],vs[0][1],.066))
 o=mesh(name,origin,[V(p)-origin for p in vs],fs,'edge',0,parent)
 me=o.data;me.materials.append(mats['Track'])
 uv=me.uv_layers.new()
 for f in me.polygons:
  if all(me.vertices[i].co.z+origin.z>=.1519 for i in f.vertices):f.material_index=1
  for i in f.loop_indices:
   idx=me.loops[i].vertex_index;uv.data[i].uv=(idx//n*(d-a)/N,(idx%n)/n)
 return o
def sleeper(x,y,t,length):
 box('Timber',(x,y,.0275),(.218,length,.055),'wood',.005,rot=Quaternion(Z,t))
def plate(x,y,t,slide=False):
 box('Chair',(x,y,.0605),(.172,.201 if not slide else .122,.011),'iron',.002,rot=Quaternion(Z,t))
 if draft:return
 for side in (-1,1):
  if slide:continue
  def pos(q,z):return (x-q*sin(t),y+q*cos(t),z)
  box('Clip',pos(.051*side,.076),(.084,.045,.015),'edge',.003,rot=Quaternion(Z,t))
  cyl('Dog',pos(.062*side,.089),.015,.019,'rim',Z,.001,N=6)
def socket(name,x,y,t):
 o=empty(name,(x,y,.155));o.rotation_euler.z=t;o.empty_display_type='ARROWS';o.empty_display_size=.24
