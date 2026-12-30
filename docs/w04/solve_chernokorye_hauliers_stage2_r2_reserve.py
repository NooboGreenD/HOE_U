"""Stage2 R2 reserve: actual Stage1 terminal, historic surveyed terrain interpolation only. No construction."""
import hashlib,json,math,heapq
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');R=Path(r'E:/HOE_5/HOE_U/docs/w04')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
a=R/'chernokorye-hauliers-explicit-rows-v5.json';b=R/'chernokorye-hauliers-route-optimization-v1.json';sv=D/'lower_posad_stage2_candidate_survey.json';rd=D/'hauliers_native_v5_saved_readback.json';assert sha(a)=='3E388F3D9EBAD7C9B8D432885007D7D735CA789489D1A7328018CAA9067F68A1' and sha(b)=='C1B6EE178D9948F452A820520732326BD37B2757E9A35416E78C4C36D71492E2' and sha(rd)=='3C13E57E0257290A4BCAE3388E76C0B89D1CCD0D83F106DC18A706715E8634EE'
d=read(a);old=read(b);assert read(rd)['status']=='NATIVE_HAULIERS_V5_SAVED_READBACK_PASS'
last=d['rows'][-1];off=d['native_offsets_m'];m=len(off);rows=[q for q in old['new_horizontal_sections'] if q['s']>=last['s']-1e-8];assert rows[0]['xy']==last['xy'] and rows[0]['t']==last['t']
G={(v['x'],v['y']):v['terrain']['z'] for v in read(sv)['coarse_2m_targeted_1m']}
def H(x,y):
 for pitch in(1,2):
  i=math.floor(x/pitch)*pitch;j=math.floor(y/pitch)*pitch;keys=[(i,j),(i+pitch,j),(i+pitch,j+pitch),(i,j+pitch)]
  if all(k in G for k in keys):
   t=(x-i)/pitch;u=(y-j)/pitch;return sum(G[k]*w for k,w in zip(keys,((1-t)*(1-u),t*(1-u),t*u,(1-t)*u)))
 raise ValueError((x,y))
def xy(q,o):x,y=q['xy'];tx,ty=q['t'];return [x-ty*o,y+tx*o]
P=[];soil=[]
for q in rows:
 p=[xy(q,o)for o in off]
 try:g=[H(*v)for v in p]
 except ValueError:break
 P.append(p);soil.append(g)
P=P[:len(soil)];soil[0]=last['ground_z'];rows=rows[:len(P)]
def solve(n,fill,smooth=False):
 links=[[]for _ in range(m*n)];lower=[];upper=[];target=[]
 for i in range(n):
  for j in range(m):
   k=i*m+j;lower.append(soil[i][j]+.035);upper.append(soil[i][j]+fill);target.append(soil[i][j]+.035)
   if i==0:lower[k]=upper[k]=last['native_top_z_m'][j]
   if i:
    delta=.118*math.dist(P[i][j],P[i-1][j]);links[k].append((k-m,delta));links[k-m].append((k,delta))
   if j:
    delta=.06*(off[j]-off[j-1]);links[k].append((k-1,delta));links[k-1].append((k,delta))
 # Incoming grade per lane from actual saved Stage1, stay within 1pp and 11.8 cap.
 for j in range(m):
  g=d['grade_by_interval_pct'][-1][j]/100.;run=math.dist(P[1][j],P[0][j]);lower[m+j]=max(lower[m+j],last['native_top_z_m'][j]+max(-.118,g-.01)*run);upper[m+j]=min(upper[m+j],last['native_top_z_m'][j]+min(.118,g+.01)*run)
 Z=lower[:];hp=[(-v,k)for k,v in enumerate(Z)];heapq.heapify(hp)
 while hp:
  v,k=heapq.heappop(hp);v=-v
  if v<Z[k]-1e-9:continue
  for j,delta in links[k]:
   if v-delta>Z[j]+1e-9:Z[j]=v-delta;heapq.heappush(hp,(-(v-delta),j))
 if max(x-y for x,y in zip(Z,upper))>1e-7:return None
 if smooth:
  for it in range(500):
   for k in(range(m,len(Z))if it%2==0 else range(len(Z)-1,m-1,-1)):
    i,j=divmod(k,m);a=target[k]*.4;w=.4
    if 0<i<n-1:
     pp=math.dist(P[i-1][j],P[i][j]);nn=math.dist(P[i][j],P[i+1][j]);a+=4*(Z[k-m]*nn+Z[k+m]*pp)/(pp+nn);w+=4
    if 0<j<m-1:
     l=off[j]-off[j-1];r=off[j+1]-off[j];a+=1.2*(Z[k-1]*r+Z[k+1]*l)/(l+r);w+=1.2
    lo=max([lower[k]]+[Z[q]-dd for q,dd in links[k]]);hi=min([upper[k]]+[Z[q]+dd for q,dd in links[k]])
    if lo<=hi+1e-9:Z[k]=max(lo,min(hi,a/w))
 assert max(max(l-z,z-u,0.)for l,z,u in zip(lower,Z,upper))<1e-7
 assert max(abs(Z[k]-Z[j])-dd for k,edges in enumerate(links)for j,dd in edges)<1e-7
 return [Z[i*m:(i+1)*m]for i in range(n)]
scenarios=[]
for fill in (.85,1.10,1.20,1.25,1.35,1.65,2.0):
 n=0
 for i in range(2,len(rows)+1):
  if solve(i,fill) is None:break
  n=i
 scenarios.append({'fill_cap_m':fill,'prefix_rows':n,'end_s':rows[max(0,n-1)]['s'],'end_xy':rows[max(0,n-1)]['xy']})
# Reserve 5.7m after R2 X17, enough for a later exact 7.56m T patch with 4.3m node envelope; final barrier must sit beyond envelope.
n=next(i+1 for i,q in enumerate(rows)if q['xy'][0]>=22.7);Z=solve(n,1.20,True);assert Z
def interp(o,zs):
 for j,(a,b)in enumerate(zip(off,off[1:])):
  if a-1e-8<=o<=b+1e-8:return zs[j]+(zs[j+1]-zs[j])*(o-a)/(b-a)
 raise ValueError(o)
result=[]
for i,(q,h)in enumerate(zip(rows,Z)):
 pr=[[ *xy(q,o),interp(o,h)+.1125]for o in d['paver_offsets_m']]
 cr=[[ *xy(q,o),interp(o,h)+.1475]for o in d['curb_offsets_m']]
 result.append({'s':q['s'],'stage2_s':q['s']-last['s'],'xy':q['xy'],'t':q['t'],'native_center_z':h[5],'native_vertices_xyz':[[*p,z]for p,z in zip(P[i],h)],'native_top_z_m':h,'paver_vertices_xyz':pr,'curb_vertices_xyz':cr,'terrain_interpolated_z':soil[i]})
assert result[0]['native_top_z_m']==last['native_top_z_m'] and all(math.dist(x,y)<1e-7 for x,y in zip(result[0]['paver_vertices_xyz'],last['paver_vertices_xyz'])) and all(math.dist(x,y)<1e-7 for x,y in zip(result[0]['curb_vertices_xyz'],last['curb_vertices_xyz']))
aa,bb=next((x,y)for x,y in zip(result,result[1:])if x['xy'][0]<=17<=y['xy'][0]);t=(17-aa['xy'][0])/(bb['xy'][0]-aa['xy'][0]);node={'xy':[17.,aa['xy'][1]+t*(bb['xy'][1]-aa['xy'][1])],'s':aa['s']+t*(bb['s']-aa['s']),'center_z':aa['native_center_z']+t*(bb['native_center_z']-aa['native_center_z']),'native_top_z':[x+t*(y-x)for x,y in zip(aa['native_top_z_m'],bb['native_top_z_m'])]}
fill=max(z-g for v,w in zip(Z,soil)for z,g in zip(v,w));cut=max(0.,max(g-z for v,w in zip(Z,soil)for z,g in zip(v,w)));grades=[(Z[i][j]-Z[i-1][j])/math.dist(P[i][j],P[i-1][j])*100 for i in range(1,n)for j in range(m)]
out={'status':'OFFLINE_R2_RESERVE_HISTORIC_TERRAIN_INTERPOLATION_NOT_BUILT','stage1_source_sha256':sha(a),'stage1_readback_sha256':sha(rd),'horizontal_optimization_sha256':sha(b),'historic_terrain_survey_sha256':sha(sv),'seam_exact_saved_stage1':last,'rows':result,'native_offsets_m':off,'paver_offsets_m':d['paver_offsets_m'],'curb_offsets_m':d['curb_offsets_m'],'grade_max_pct':max(map(abs,grades)),'max_fill_m':fill,'max_cut_m':cut,'scenarios':scenarios,'R2_node':node,'stage2_terminal':result[-1]['xy'],'stage2_length_m':result[-1]['stage2_s'],'scope':'Historic actual grid interpolation only after Stage1; fresh exact row/terrain, occupancy, current rail, actual native and overlay seam, positive barrier replacement in one transaction required. New engineered retaining bed up to 1.20m allowed only after actual proof. R2 junction and one pedestrian feeder reserved; no permanent crossing/turn or East merge claimed. Existing guarded end barrier must remain until Stage2 native and new temporary barrier verified, then remove only old barrier actor in same exact controlled save.'}
dest=R/'chernokorye-hauliers-stage2-r2-reserve.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('STAGE2 RESERVE',node,result[-1]['xy'],'length',out['stage2_length_m'],'fill',fill,'grade',out['grade_max_pct'],'SHA',sha(dest))