"""Offline connected lower street/pedestrian nodes on actual surveyed terrain, no arbitrary roadway traffic certification."""
import json,pathlib,math,hashlib,bisect,itertools
D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();F=D/'lower_integrated_actual_prefit.json';A=D/'lower_integrated_urban_actual_ALL_20261230_034417.json';assert sha(F)=='00BC250E32B45117ECF94584578DB91685FC6C9A0C622B450FAC95EEF332B840'and sha(A)=='1A7A279F75BEF957DFE629A8D9B165BA8ABCC7E3CB61E6FDF3DF01507B3E4D2D';f=json.load(open(F));s=json.load(open(A));H=3.78;AX=AY=-.04;MAXGRADE=.12;LOWER_GRADE=.18
# Exact 2D survey-grid interpolation within actual node window. Later UE probe all authored rows and cells, no landscape edits.
def interp2(rows):
 G={(round(p['x'],6),round(p['y'],6)):p['terrain']['xyz'][2]for p in rows};X=sorted({x for x,y in G});Y=sorted({y for x,y in G});assert len(X)*len(Y)==len(G)
 def z(x,y):
  i=max(0,min(len(X)-2,bisect.bisect_right(X,x)-1));j=max(0,min(len(Y)-2,bisect.bisect_right(Y,y)-1));a,b=X[i:i+2];c,d=Y[j:j+2];assert a-1e-6<=x<=b+1e-6 and c-1e-6<=y<=d+1e-6;t=(x-a)/(b-a);u=(y-c)/(d-c);return sum(w*G[k]for w,k in zip(((1-t)*(1-u),t*(1-u),t*u,(1-t)*u),((a,c),(b,c),(b,d),(a,d))))
 return z

def lerp(a,b,t):return [(1-t)*x+t*y for x,y in zip(a,b)]
def row_at(rows,dist):
 stations=[q['station']for q in rows];i=max(0,min(len(rows)-2,bisect.bisect_right(stations,dist)-1));a,b=rows[i:i+2];t=(dist-a['station'])/(b['station']-a['station']);assert -.000001<=t<=1.000001
 return dict(station=dist,center_xy=lerp(a['center_xy'],b['center_xy'],t),offsets=a['offsets'],terrain_z=lerp(a['terrain_z'],b['terrain_z'],t))
def slice_rows(rows,lo,hi):return [row_at(rows,lo)]+[dict(station=q['station'],center_xy=q['center_xy'],offsets=q['offsets'],terrain_z=q['terrain_z'])for q in rows if lo+1e-7<q['station']<hi-1e-7]+[row_at(rows,hi)]
rr={n:f['roads'][n]['grade12']['rows']for n in ('R1_B055_Right','R2_Parallel','LowerCrosslink')};rows={n:slice_rows(v,0,v[-1]['station']-H)for n,v in rr.items()if n!='LowerCrosslink'};rows['LowerCrosslink']=slice_rows(rr['LowerCrosslink'],H,rr['LowerCrosslink'][-1]['station']-H)
# Actual road width 7.56m uses subset offsets ±3.78 from existing ±4.3 survey; retain outer ±4.3 as toe re-probe only.
def base(row):return max(z+.04+.04*x for x,z in zip(row['offsets'],row['terrain_z'])if abs(x)<=H+1e-7)
# Minimal support datum for a node at actual terrain plus matching adjacent trimmed edge. Both roads' common crossfall -4% yields exact plane.
nodes={}
for name,X,road in [('R1_Lower',-18,'R1_B055_Right'),('R2_Lower',17,'R2_Parallel')]:
 Y=-66;g=interp2(s['junctions'][name]);N=math.ceil(2*H/.5);pts=[(X-H+2*H*i/N,Y-H+2*H*j/N)for i in range(N+1)for j in range(N+1)];datum=max(g(x,y)+.04-AX*(x-X)-AY*(y-Y)for x,y in pts);datum=max(datum,base(rows[road][-1])-AY*H)
 b=rows['LowerCrosslink'][0 if X<0 else -1];dx=H if X<0 else -H;datum=max(datum,base(b)-AX*dx);nodes[name]=dict(x=X,y=Y,z=datum,g=g,points=pts,spine=road,lower_dx=dx)
# Ensure compatible lower fixed endpoints under 12% grade. Raise only lower node when necessary; no below-ground datum.
L=rows['LowerCrosslink'][-1]['station']-rows['LowerCrosslink'][0]['station'];n1,n2=nodes['R1_Lower'],nodes['R2_Lower'];a=n1['z']+AX*H;b=n2['z']-AX*H
if a-b>LOWER_GRADE*L:n2['z']+=a-b-LOWER_GRADE*L
if b-a>LOWER_GRADE*L:n1['z']+=b-a-LOWER_GRADE*L
# Endpoints may need to cover actual route interior majorant. Iteratively raise each node to its necessary adjacent profile.
for repeat in range(3):
 for name,n in nodes.items():
  q=rows[n['spine']];need=max(base(v)-MAXGRADE*abs(q[-1]['station']-v['station'])for v in q);n['z']=max(n['z'],need-AY*H)
  q=rows['LowerCrosslink'];idx=0 if n['x']<0 else -1;need=max(base(v)-LOWER_GRADE*abs(q[idx]['station']-v['station'])for v in q);n['z']=max(n['z'],need-AX*n['lower_dx'])
 a=n1['z']+AX*H;b=n2['z']-AX*H
 if a-b>LOWER_GRADE*L:n2['z']+=a-b-LOWER_GRADE*L
 if b-a>LOWER_GRADE*L:n1['z']+=b-a-LOWER_GRADE*L

def majorant(name,q,fix,limit=MAXGRADE):
 pairs=[(v['station'],base(v))for v in q]+[(q[i]['station'],z)for i,z in fix.items()];centers=[max(z-limit*abs(v['station']-t)for t,z in pairs)for v in q]
 for i,z in fix.items():assert abs(centers[i]-z)<1e-7,(name,i,centers[i],z)
 out=[];fill=[]
 for v,z in zip(q,centers):
  offsets=[o for o in v['offsets']if abs(o)<=H+1e-7];ground=[g for o,g in zip(v['offsets'],v['terrain_z'])if abs(o)<=H+1e-7];Z=[z-.04*o for o in offsets];fill.extend(a-b for a,b in zip(Z,ground));out.append(dict(station=v['station'],center_xy=v['center_xy'],center_z=z,offsets=offsets,z=Z,ground_z=ground))
 grade=max(abs(a-b)/(q[i+1]['station']-q[i]['station'])for i,(a,b)in enumerate(zip(centers,centers[1:])));assert grade<=limit+1e-8 and min(fill)>=.03999;return dict(rows=out,max_fill_m=max(fill),grade_pct=grade*100,transverse_grade_pct=-4,min_fill_m=min(fill),fixed_endpoints=fix)
roads={'R1_B055_Right':majorant('R1',rows['R1_B055_Right'],{-1:n1['z']+AY*H}),'R2_Parallel':majorant('R2',rows['R2_Parallel'],{-1:n2['z']+AY*H}),'LowerCrosslink':majorant('Lower',rows['LowerCrosslink'],{0:n1['z']+AX*H,-1:n2['z']-AX*H},LOWER_GRADE)}
# Exact corner geometry, shared boundary heights (three or five offsets per road). Junction center square is a walkable civic turn, NOT cart turn certified.
for name,n in nodes.items():
 fill=[n['z']+AX*(x-n['x'])+AY*(y-n['y'])-n['g'](x,y)for x,y in n['points']];assert min(fill)>=.03999;n['max_fill_m']=max(fill);n['min_fill_m']=min(fill);n['xy_bounds']=[n['x']-H,n['y']-H,n['x']+H,n['y']+H];n['plane']=[n['z'],AX,AY];n['surface_probes']=[[x,y,n['z']+AX*(x-n['x'])+AY*(y-n['y']),n['g'](x,y)]for x,y in n['points']];del n['g'];del n['points']
# Exact adjacent seam check all matching lateral offsets at fixed ends.
seams=[]
for name,n in nodes.items():
 for road,i in [(n['spine'],-1),('LowerCrosslink',0 if n['x']<0 else -1)]:
  q=roads[road]['rows'][i];x,y=q['center_xy'];t=(1,0)if road=='LowerCrosslink'else(0,-1);nx,ny=-t[1],t[0];err=max(abs(z-(n['z']+AX*(x+nx*o-n['x'])+AY*(y+ny*o-n['y'])))for o,z in zip(q['offsets'],q['z']));assert err<1e-7;seams.append(dict(node=name,road=road,row=i,height_error_m=err))
# B055 feeder exact pedestrian approach still separate actual square/Hauliers node not built. Garden access pedestrian only, no road connection claim.
out=dict(status='CONNECTED_LOWER_PEDESTRIAN_STRUCTURE_OFFLINE_PREFIT_NOT_PLACEMENT',actual_survey_sha256=sha(A),prefit_sha256=sha(F),roads=roads,nodes=nodes,seams=seams,footpath_B055=f['roads']['B055_RightTurn']['grade12'],future_garden_pedestrian=f['roads']['GardenLowerArrivalReserve']['grade18_hard'],cart_turning_certified=False,Hauliers_north_connections_built=False,limitations=['Actual no-cut profile with 7.56m total width and 4% transverse plane. Lower corner squares trim adjacent arms at 3.78m exactly; no overlap, four exact seam cross-sections.','Only pedestrian/city skeleton: no 10m cart turn or traffic proof. Future cart corner needs swept radius and real route junction. Upper Hauliers links remain conditional.','Require localized retaining support and safety guards wherever exposed drop>0.45m, especially R2 and lower corner platforms. Actual row/node triangulation and seam collision before any save.'])
p=R/'chernokorye-lower-connected-streets-prefit-v2.json';assert not p.exists();p.write_text(json.dumps(out,indent=2),encoding='utf8');print(sha(p),[(k,v['grade_pct'],v['max_fill_m'])for k,v in roads.items()],[(k,v['z'],v['max_fill_m'])for k,v in nodes.items()],seams)

