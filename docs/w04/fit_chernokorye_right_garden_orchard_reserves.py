"""Measured terrain orchard/kitchen-garden pockets next to right contour, no actor placement."""
import pathlib,json,hashlib,math,itertools
DOC=pathlib.Path(r'E:/HOE_5/HOE_U/docs/w04');R=DOC/'fit_chernokorye_right_garden_contour_link.py';P=DOC/'chernokorye-right-garden-primary-contour-v1.json';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();assert sha(R)=='3CBF6BF9D94E36D72FAC732475132254871B7A52F2E0785878E2C80CBBFABC15'and sha(P)=='2C25307E01F0D6397B6C13B837ED968791F3ADA1107DBB434DA55DB7E105B9B8';ns={};exec(compile(R.read_text(encoding='utf-8-sig').split('# At garden terminal')[0],str(R),'exec'),ns,ns);getz,clr,rect,intersects=map(ns.get,['getz','clr','rect','intersects']);p=json.load(open(P));rows=p['rows'];chosen=[]
# Three functional reserve pockets (near lower, mid-contour, GardenShelf approach), only actual-data natural terrain, no flattening or auto props.
for name,lo,hi in [('LowerKitchenGardens',35,75),('MidOrchardTerrace',90,135),('GardenShelfOrchard',155,195)]:
 cand=[]
 for q in rows:
  if not lo<=q['station_m']<=hi:continue
  x,y=q['center_xy'];nx,ny=q['normal'];ang=math.degrees(math.atan2(-nx,ny));# choose outward south/right along slope, optional opposite if actual fit better
  for side in (-1,1):
   for off in (10.,14.,20.):
    xx,yy=x+nx*side*off,y+ny*side*off;W,L=(14.,10.)if name!='MidOrchardTerrace'else(18.,12.);shape=rect(xx,yy,W,L,ang)
    if not clr(shape)or any(intersects(shape,v['polygon'])for v in chosen):continue
    # preserve actual 2.4m corridor + 3m margin, no crossing path.
    if min(math.dist((xx,yy),z['center_xy'])for z in rows)<L/2+3.0:continue
    c,s=math.cos(math.radians(ang)),math.sin(math.radians(ang));N=math.ceil(W/2.5);M=math.ceil(L/2.5);grid=[]
    for i,j in itertools.product(range(N+1),range(M+1)):
     a=-W/2+W*i/N;b=-L/2+L*j/M;X,Y=xx+c*a-s*b,yy+s*a+c*b;g=getz(round(X,6),round(Y,6));grid.append((i,j,X,Y,g))
    if any(v[-1]is None for v in grid):continue
    z={(i,j):h for i,j,x,y,h in grid};grade=max(abs(z[i,j]-z[i+1,j])/(W/N)*100 for i in range(N)for j in range(M+1));grade=max(grade,max(abs(z[i,j]-z[i,j+1])/(L/M)*100 for i in range(N+1)for j in range(M)));rel=max(z.values())-min(z.values())
    if grade>18 or rel>2.1:continue
    # No level fill platform. Prefer low gradient and on obvious outward right side near path.
    score=(grade+rel*2+abs(off-10)*.2+(1.5 if side==-1 else 0),q['station_m']);cand.append((score,dict(name=name,center=[xx,yy],station_m=q['station_m'],polygon=shape,width_length_m=[W,L],yaw_deg=ang,side=side,path_center=q['center_xy'],score=score,grade_pct=grade,terrain_range=[min(z.values()),max(z.values())],terrain_relief_m=rel,actual_screen_grid=[[X,Y,h]for i,j,X,Y,h in grid],mode='natural_contour_orchard_no_flattening',future_dense_survey_required=True)))
 if cand:chosen.append(min(cand,key=lambda q:q[0])[1])
 else:print(name,'NO RESERVE')
out=dict(status='RIGHT_GARDEN_ORCHARD_ACTUAL_DATA_RESERVE_NOT_PLACEMENT',primary_source_sha256=sha(P),plots=chosen,notes=['Natural soil gardening pockets following actual sampled terrain, no giant fill or random trees. Exact access spur and full current actor/terrain readback required; choose small contour-following beds/trees after pedestrian path verified.','No forced trees on steep land, no housing/rail/bridge overlap; old top occupancy conservatively excluded. Actual source map readback may invalidate any reserve.']);q=DOC/'chernokorye-right-garden-orchard-reserves-v1.json';assert not q.exists();q.write_text(json.dumps(out,indent=2),encoding='utf8');print(sha(q),[(v['name'],v['center'],v['width_length_m'],v['grade_pct'],v['terrain_relief_m'])for v in chosen])
