"""Measured lower-end pedestrian garden access and modest soil terrace blockout, no vegetation props or claim of current geographic garden anchor."""
import json,pathlib,math,hashlib,bisect,itertools
R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();A=D/'lower_integrated_urban_actual_ALL_20261230_034417.json';P=R/'chernokorye-lower-connected-streets-prefit-v2.json';S=R/'chernokorye-lower-street-skeleton-cells-v3.json';assert sha(A)=='1A7A279F75BEF957DFE629A8D9B165BA8ABCC7E3CB61E6FDF3DF01507B3E4D2D'and sha(P)=='17E887AA009D5440C67AA89A04224446A9EC29F5EFF6ADEA64A0B9E18CB43DCC'and sha(S)=='739FFB070A03C3A62A3AC738A59C2DB9184E73DE212576B7CC9CEA49B2324A1B';a=json.load(open(A));p=json.load(open(P));s=json.load(open(S));assert not any(any(k in q['label'].lower()for k in('garden','training','orchard'))for q in a['anchor_candidates']);G={(round(q['x'],6),round(q['y'],6)):q['terrain']['xyz'][2]for q in a['grid']['lower_garden_outer_fresh']};X=sorted({x for x,y in G});Y=sorted({y for x,y in G});assert len(X)*len(Y)==len(G)
def H(x,y):
 i=max(0,min(len(X)-2,bisect.bisect_right(X,x)-1));j=max(0,min(len(Y)-2,bisect.bisect_right(Y,y)-1));a,b=X[i:i+2];c,d=Y[j:j+2];assert a-1e-6<=x<=b+1e-6 and c-1e-6<=y<=d+1e-6;t=(x-a)/(b-a);u=(y-c)/(d-c);return sum(w*G[k]for w,k in zip(((1-t)*(1-u),t*(1-u),t*u,(1-t)*u),((a,c),(b,c),(b,d),(a,d))))
def lerp(a,b,t):return [(1-t)*x+t*y for x,y in zip(a,b)]
cells=[];path=[]
def cell(id,P,mat='Paver'):
 g=[];fill=[]
 for u in(0,.25,.5,.75,1):
  for v in(0,.25,.5,.75,1):
   x,y,z=lerp(lerp(P[0],P[1],u),lerp(P[3],P[2],u),v);h=H(x,y);g.append(h);fill.append(z-h)
 assert min(fill)>=-.015 and max(fill)<=1.2,(id,min(fill),max(fill),P);cells.append(dict(kind=id,mat=mat,vertices=P,min_fill_m=min(fill),max_fill_m=max(fill),ground_min=min(g)))
# R2 east corner node x=20.78, exact 1.8m opening over 4% slope along Y. Lower arrival center x44,y-69, actual soil.
n=p['nodes']['R2_Lower'];X0,Y0=20.78,-66.;z0=n['z']-.04*3.78;X1,Y1=44.,-69.;z1=max(H(X1,Y1+v)+.04*v for v in(-.9,0,.9))+.14;dx,dy=X1-X0,Y1-Y0;L=math.hypot(dx,dy);N=math.ceil((z0-z1)/.17);assert 24<=N<=36;rise=(z0-z1)/N;flights=4;breaks=[round(N*i/flights)for i in range(1,flights)];run=(L-1.2*len(breaks))/N;assert run>=.3 and .10<=rise<=.17;station=0.;z=z0

def row(t,z):x,y=X0+dx*t/L,Y0+dy*t/L;return [[x,y-.9,z+.036],[x,y+.9,z-.036]]
for i in range(N):
 # Descending tread, then landing after every ~8 risers, no continuous steep cart ramp pretend.
 z-=rise;A0=row(station,z);B0=row(station+run,z);cell('garden_descent_tread',[A0[0],B0[0],B0[1],A0[1]]);path.append([(A0[0][j]+A0[1][j]+B0[0][j]+B0[1][j])/4 for j in(0,1,2)]);station+=run
 if i+1 in breaks:
  A0=row(station,z);B0=row(station+1.2,z);cell('garden_descent_landing',[A0[0],B0[0],B0[1],A0[1]]);path.append([(A0[0][j]+A0[1][j]+B0[0][j]+B0[1][j])/4 for j in(0,1,2)]);station+=1.2
assert abs(station-L)<1e-7 and abs(z-z1)<1e-7
# Small recognizable lower arrival paved platform, grade matches path terminal along Y. Avoid fenced-in pad; exact route turns south into garden walk.
def arrival(x,y):return [x,y,z1-.04*(x-X1)-.04*(y-Y1)]
# y range terminal row exactly plus safe elbow. Platform is east of path endpoint, no overlap.
for a,b in zip([44.,45.2],[45.2,46.4]):
 for y,Yy in [(-70.8,-69.9),(-69.9,-68.1),(-68.1,-67.8)]:cell('garden_lower_arrival',[arrival(a,y),arrival(b,y),arrival(b,Yy),arrival(a,Yy)])
# Up-slope path goes SOUTH in actual C1 coordinates from lower arrival. Real measured elevation increases .5m+, not fictional viewpoint.
px=45.2;half=.9;startY=-70.8;endY=-84.8;start=arrival(px,startY)[2];stations=[startY,-72.4,-74.0,-75.5,-77.0,-78.5,-80.0,-82.0,-84.8];base=[max(H(px-half,y),H(px,y),H(px+half,y))+.065 for y in stations];# minimum no-cut smooth majorant, fixed arrival edge
assert start>=base[0]-.015;z=[max(v-.12*abs(y-t)for v,t in zip(base,stations))for y in stations];z[0]=start
for i in range(1,len(z)):z[i]=max(z[i],z[i-1]-.12*abs(stations[i]-stations[i-1]));assert abs(z[i]-z[i-1])/abs(stations[i]-stations[i-1])<=.12+1e-8
for i,(y,Yy)in enumerate(zip(stations,stations[1:])):
 a0,a1=[px-half,y,z[i]+.036],[px+half,y,z[i]-.036];b0,b1=[px-half,Yy,z[i+1]+.036],[px+half,Yy,z[i+1]-.036];cell('garden_uphill_path',[a0,b0,b1,a1]);path.append([(a0[j]+a1[j]+b0[j]+b1[j])/4 for j in(0,1,2)])
# Two small garden soil terraces east/right of this path, separated by natural strip. Level soil with 1.5% fall; no fake vegetation, no blanket fill.
plots=[]
for i,(y0,y1)in enumerate([(-76.8,-72.8),(-82.4,-78.4)]):
 x0,x1=46.1,48.5;points=[(x0+(x1-x0)*j/4,y0+(y1-y0)*k/6)for j in range(5)for k in range(7)];top=max(H(x,y)+.015*(x-x0)+.015*(y-y0)for x,y in points)+.07
 def pt(x,y):return[x,y,top-.015*(x-x0)-.015*(y-y0)]
 for j in range(4):
  a0=x0+(x1-x0)*j/4;a1=x0+(x1-x0)*(j+1)/4
  for k in range(6):
   yA=y0+(y1-y0)*k/6;yB=y0+(y1-y0)*(k+1)/6;cell('garden_soil_terrace_'+str(i+1),[pt(a0,yA),pt(a1,yA),pt(a1,yB),pt(a0,yB)],'Soil')
 plots.append(dict(id=i+1,bounds=[x0,y0,x1,y1],area_m2=(x1-x0)*(y1-y0),soil_top_z=top,material='/Game/HOE/Art/Environment/Ashwood/Materials/MI_Dress_Soil',vegetation_not_placed=True))
# Exact polygon non-overlap with existing skeleton and reserved house footprints from integrated plan; preserve all source nodes.
e={};exec((R/'chernokorye-rear-court-infill-v2.py').read_text(encoding='utf-8-sig').split('thresholds={}')[0],e);clip=e['clip'];area=e['area'];polys=[[v[:2]for v in q['vertices']]for q in cells];old=[[v[:2]for v in q['vertices']]for q in s['cells']];reserve=json.load(open(R/'chernokorye-lower-integrated-urban-reserve-v1.json'));old+=[q['polygon']for q in reserve['lots']];over=[]
for i,Aq in enumerate(polys):
 for j,Bq in enumerate(old+polys[i+1:]):
  ov=abs(area(clip(Aq,Bq)))
  if ov>1e-7:over.append((i,j,ov))
assert not over,over
out=dict(status='GARDEN_LOWER_ARRIVAL_TERRACE_BLOCKOUT_OFFLINE_NO_PLACEMENT',actual_survey_sha256=sha(A),skeleton_sha256=sha(S),connected_prefit_sha256=sha(P),cells=cells,garden_anchor_not_found=True,geographic_garden_move_not_claimed=True,lower_arrival_xy=[X1,Y1],upper_path_end_xy=[px,endY],actual_descent_height_m=z0-z1,actual_uphill_rise_m=z[-1]-start,descending_steps=N,riser_m=rise,tread_m=run,landing_count=len(breaks),garden_beds=plots,max_fill_m=max(q['max_fill_m']for q in cells),future_actual_vegetation=False,route_pedestrian_only=True,note='The measured terrain actually falls east, then rises south at the proposed lower arrival. Pedestrian stair descent brings player to lower garden entrance, then actual uphill path/terrace beds further right; no main terrain cuts or fake road. Existing public/open landscaping concepts not relocated without actual garden anchor. Soil bed visual uses existing local material only; actual solve and actual source node seam/route/collision required.')
p=R/'chernokorye-lower-garden-arrival-v1.json';assert not p.exists();p.write_text(json.dumps(out,indent=2),encoding='utf8');print(sha(p),'cells',len(cells),'descent',z0-z1,'steps',N,'rise',rise,'run',run,'uphill',out['actual_uphill_rise_m'],'fill',out['max_fill_m'])

