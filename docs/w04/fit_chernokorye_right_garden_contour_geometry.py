"""Exact primary right garden conditional miter rows and dense survey export; no placement."""
import pathlib,hashlib,json,math,itertools
D=pathlib.Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=pathlib.Path(r'E:/HOE_5/HOE_U/docs/w04');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();SRC=DOC/'fit_chernokorye_right_garden_contour_link.py';F=D/'chernokorye-right-garden-contour-screen-v1.json';assert sha(SRC)=='3CBF6BF9D94E36D72FAC732475132254871B7A52F2E0785878E2C80CBBFABC15' and sha(F)=='7E96C7097A7C190F38E8E1777049BD97DC107E516B07BD2386A5D3F26F651C8B';d=json.load(open(F));ns={};exec(compile(SRC.read_text(encoding='utf-8-sig').split('# At garden terminal')[0],str(SRC),'exec'),ns,ns);getz=ns['getz'];intersects=ns['intersects'];area=ns['m']['poly_area'];clr=ns['clr'];trans=ns['trans'];g=ns['g'];GG=ns['GG'];obstacles=ns['obstacles'];S=d['lower_garden_source_terminal'];A=d['lower_garden_outward_lead'];B=d['detached_garden_NE_lead'];T=d['detached_garden_entrance'];P=[S,A,B,T];W=[1.8,2.4,2.4,3.2];
def unit(a,b):dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);return dx/L,dy/L,L
pts=[];station=0.
for i,(a,b)in enumerate(zip(P,P[1:])):
 _,_,L=unit(a,b);n=math.ceil(L/2.5)
 for j in range(n):t=j/n;pts.append(dict(xy=[a[k]+t*(b[k]-a[k])for k in(0,1)],width=W[i]+t*(W[i+1]-W[i])))
pts.append(dict(xy=T,width=W[-1]));rows=[]
for i,q in enumerate(pts):
 p=q['xy'];half=q['width']/2
 if i:station+=math.dist(p,pts[i-1]['xy'])
 if i in (0,len(pts)-1):a,b=(p,pts[1]['xy'])if i==0 else(pts[-2]['xy'],p);t=unit(a,b);n=(-t[1],t[0]);f=1.
 else:
  a,b=unit(pts[i-1]['xy'],p),unit(p,pts[i+1]['xy']);na=(-a[1],a[0]);nb=(-b[1],b[0]);n=[na[k]+nb[k]for k in (0,1)];L=math.hypot(*n);n=(n[0]/L,n[1]/L);f=1/(n[0]*nb[0]+n[1]*nb[1]);assert f<1.4
 cross=[[p[0]+n[0]*half*f*o,p[1]+n[1]*half*f*o]for o in(-1,0,1)];terrain=[getz(round(x,6),round(y,6))for x,y in cross];assert all(v is not None for v in terrain),('covered terrain',i,cross);rows.append(dict(station_m=station,center_xy=p,width_m=q['width'],normal=list(n),miter_scale=f,row_xy=cross,terrain_screen_z=terrain))
# Exact planned source edge corner order: outward −lower Y means left normal +lower X; use actual source cell and preserve its 4% slope. Destination incoming SW means cross orientation reversed from native NE pad (native crossfall 4%).
sourceZ=[trans((44.3,-84.8,-1.4119911827660778))[2],trans((45.2,-84.8,(-1.4119911827660778-1.4839911827660779)/2))[2],trans((46.1,-84.8,-1.4839911827660779))[2]];assert math.dist(rows[0]['row_xy'][0],trans((44.3,-84.8)))<1e-7 and math.dist(rows[0]['row_xy'][2],trans((46.1,-84.8)))<1e-7;endz=GG['road']['points'][-1][2];destZ=[endz-.064,endz,endz+.064];ss=[q['station_m']for q in rows];cross=[[ (sourceZ[k]-sourceZ[1])*max(0,1-s/8)+(destZ[k]-destZ[1])*max(0,1-(ss[-1]-s)/8)for k in range(3)]for s in ss];base=[max(z-cross[i][k]for k,z in enumerate(q['terrain_screen_z']))+.025 for i,q in enumerate(rows)];base[0]=sourceZ[1];base[-1]=destZ[1];center=[max(z-.18*abs(s-t)for z,t in zip(base,ss))for s in ss];assert abs(center[0]-sourceZ[1])<1e-6 and abs(center[-1]-destZ[1])<1e-6,('fixed endpoint violates live-data screen',center[0],sourceZ[1],center[-1],destZ[1]);
for i,(q,z)in enumerate(zip(rows,center)):q['top_screen_z']=[z+v for v in cross[i]];q['fill_screen_m']=[v-w for v,w in zip(q['top_screen_z'],q['terrain_screen_z'])]
polys=[];dense=[]
for i,(a,b)in enumerate(zip(rows,rows[1:])):
 for k in (0,1):
  p=[a['row_xy'][k],b['row_xy'][k],b['row_xy'][k+1],a['row_xy'][k+1]];cr=[(p[j][0]-p[j-1][0])*(p[(j+1)%4][1]-p[j][1])-(p[j][1]-p[j-1][1])*(p[(j+1)%4][0]-p[j][0])for j in range(4)];assert abs(area(p))>1e-8 and not(min(cr)<-1e-8<max(cr)) and clr(p),('folded/occupied cell',i,k,p);polys.append(p)
  for u,v in itertools.product((0.,.25,.5,.75,1.),repeat=2):
   x,y=(sum(w*q[k0]for w,q in zip(((1-u)*(1-v),u*(1-v),u*v,(1-u)*v),p))for k0 in (0,1));dense.append([round(x,6),round(y,6)])
for i,a in enumerate(polys):
 for b in polys[i+1:]:assert not intersects(a,b),('self intersect',i,a,b)
# Primary exact incoming/outgoing source seam and adjacent rays all widths, plus actual offside controls. Do not treat plan Z as current verified source.
for row in rows:
 x,y=row['center_xy'];nx,ny=row['normal'];half=row['width_m']/2*row['miter_scale'];dense.extend([[round(x+nx*t,6),round(y+ny*t,6)]for t in(-half-.55,-half-.15,half+.15,half+.55)])
# Additional survey narrow alternatives, not placement. Widen near exact blocked target and grade seam to test other actual landings; 2.5m cells and ±3m cross samples.
alt=[]
for q in d['routes'][1:]:
 st=q['stepped_screen'];pts=st['control_points'];
 for a,b in zip(pts,pts[1:]):
  dx,dy,L=unit(a,b);nx,ny=-dy,dx;N=math.ceil(L/2.5)
  for i in range(N+1):
   t=i/N;x,y=a[0]+dx*L*t,a[1]+dy*L*t
   alt.extend([[round(x+nx*o,6),round(y+ny*o,6)]for o in(-3.,-1.2,0.,1.2,3.)])
 # candidate upper transfer exact local alternate landing and 5m obstructed gap
alt.extend([[x,y]for x in range(85,136,2)for y in range(-75,-29,2)])
plan=dict(status='RIGHT_GARDEN_PRIMARY_ACTUAL_DATA_GEOMETRY_SCREEN_NOT_BUILD_APPROVED',source_route_screen_sha256=sha(F),frame_cm_yaw=d['frame_cm_yaw'],route_length_m=ss[-1],rows=rows,cells_count=len(polys),max_screen_grade_pct=max(abs(a-b)/(q-p)*100 for a,b,p,q in zip(center,center[1:],ss,ss[1:])),max_screen_fill_m=max(v for q in rows for v in q['fill_screen_m']),min_screen_fill_m=min(v for q in rows for v in q['fill_screen_m']),source_seam_screen_xyz=[[x,y,z]for (x,y),z in zip(rows[0]['row_xy'],sourceZ)],destination_seam_screen_xyz=[[x,y,z]for (x,y),z in zip(rows[-1]['row_xy'],destZ)],primary_dense_probe_points=sorted(set(map(tuple,dense))),stepped_alternate_survey_points=sorted(set(map(tuple,alt))),source_not_assumed_saved=True,destination_not_assumed_saved=True,traffic_ready=False,notes=['Width grows from exact old garden1.8m to2.4m and ends at exact3.2m pad; native source and destination actual seam ray proof required after save/reload.','All miter cells nonfolding and zero actual-data roof/freight/prior spine intersections. Current root rail/depot/city actor bounds actual fresh preflight required.','Upper routes optional reconnaissance only, actual staircase landing design needed; do not extend primary automatically.'])
p=DOC/'chernokorye-right-garden-primary-contour-v1.json';assert not p.exists();p.write_text(json.dumps(plan,indent=2),encoding='utf8');print(sha(p),'length',ss[-1],'rows',len(rows),'cells',len(polys),'max/minfill',plan['max_screen_fill_m'],plan['min_screen_fill_m'],'grade',plan['max_screen_grade_pct'],'dense',len(plan['primary_dense_probe_points']),'alt',len(plan['stepped_alternate_survey_points']))
