"""Offline bounded native cross-section solver using frozen ACTUAL V4 rays. No map/editor writes."""
import hashlib,json,math,heapq
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
V4=D/'hauliers_explicit_rows_v4_actual_preflight.json';BANDS=D/'hauliers_tie_bands_v3_actual_preflight.json';assert sha(V4)=='B071018A443E113943A42BB27743E8B0474A37D8B12B9CB376FE0255D9A5E4F7' and sha(BANDS)=='8EC86C0F3DC1F40DB5A93B033411F9380AD32D99AF1CF4EC553DF84D4AC9315B'
d=read(V4);b=read(BANDS);assert d['status']=='EXPLICIT_ROWS_V4_READONLY_COMPLETE_NOT_APPROVAL' and b['status']=='HAULIERS_BANDS_V3_READONLY_COMPLETE_NOT_APPROVAL' and not b['issues'] and b['diagnostic']['native_carriage_seam_confirmed'];assert all(v['match']for v in d['native_seam_verification'])
assert all(set(q)=={'full_stage_grade_envelope_infeasible','prefix_m'}for q in d['issues'])
rows=d['route_rows'];off=d['native_offsets'];m=len(off);n=len(rows);seam=d['native_terminal_source_z'];assert m==11 and n==70 and rows[0]['s']==0. and 51.7<rows[-1]['s']<51.8
center=m//2;incoming=b['diagnostic']['native_slope_from_actual_spline']/100.
def xy(i,o):
 q=rows[i];x,y=q['xy'];tx,ty=q['t'];return x-ty*o,y+tx*o
P=[[xy(i,o)for o in off]for i in range(n)]
runs=[[math.dist(P[i][j],P[i-1][j])for j in range(m)]for i in range(1,n)]
def solve(cap,transition,maxgrade,incoming_tolerance,iterations=700):
 lower=[];upper=[];target=[];links=[[]for _ in range(m*n)]
 def add(a,b,dist):links[a].append((b,dist));links[b].append((a,dist))
 crosses=[]
 for i,q in enumerate(rows):
  a=min(1.,q['s']/transition);a=a*a*(3-2*a)
  # Source old profile allows 18% natural crossfall. Hold exact surveyed terminal, then blend cap to selected value.
  c=.18*(1-a)+cap*a;crosses.append(c)
  for j,o in enumerate(off):
   k=i*m+j;g=q['ground'][j];cl=.0075+min(1.,q['s']/5.)*(.035-.0075)
   lower.append(g+cl);upper.append(g+.85)
   target.append(q['prior_nominal_center_z']+(1-a)*(seam[j]-seam[center])+a*q['prior_crossfall']*o)
   if i==0:lower[k]=upper[k]=seam[j]
   if j:add(k,k-1,c*(off[j]-off[j-1]))
   if i:add(k,k-m,maxgrade*runs[i-1][j])
 run=runs[0][center];lower[m+center]=max(lower[m+center],seam[center]+(incoming-incoming_tolerance)*run);upper[m+center]=min(upper[m+center],seam[center]+(incoming+incoming_tolerance)*run)
 # All difference constraints form undirected graph. Propagate actual lower bounds via positive-cost shortest paths
 # (max envelope). This is an exact feasibility test for these pairwise bounds, not a local tilt heuristic.
 H=lower[:];hp=[(-v,k)for k,v in enumerate(H)];heapq.heapify(hp)
 while hp:
  v,k=heapq.heappop(hp);v=-v
  if v<H[k]-1e-10:continue
  for j,delta in links[k]:
   x=v-delta
   if x>H[j]+1e-10:H[j]=x;heapq.heappush(hp,(-x,j))
 vio=max(h-u for h,u in zip(H,upper))
 result={'crossfall_cap_after_transition_pct':cap*100,'transition_m':transition,'max_grade_goal_pct':maxgrade*100,'incoming_tolerance_pp':incoming_tolerance*100,'lower_envelope_upper_violation_m':max(0.,vio)}
 if vio>1e-7:return {**result,'complete':False}
 # Deterministic constrained local smoothing. Each update remains within full interval and all adjacent
 # slope constraints. Weighted longitudinal interpolation minimizes abrupt changes without losing feasibility.
 for it in range(iterations):
  for k in (range(m,len(H)) if it%2==0 else range(len(H)-1,m-1,-1)):
   i,j=divmod(k,m);a=target[k]*.8;w=.8
   if i>0 and i<n-1:
    pp=runs[i-1][j];nn=runs[i][j];a+=4*(H[k-m]*nn+H[k+m]*pp)/(pp+nn);w+=4
   if j>0 and j<m-1:
    aa=off[j]-off[j-1];bb=off[j+1]-off[j];a+=1.2*(H[k-1]*bb+H[k+1]*aa)/(aa+bb);w+=1.2
   lo=max([lower[k]]+[H[q]-dd for q,dd in links[k]]);hi=min([upper[k]]+[H[q]+dd for q,dd in links[k]])
   if lo<=hi+1e-9:H[k]=max(lo,min(hi,a/w))
 heights=[H[i*m:(i+1)*m]for i in range(n)]
 grades=[[100*(heights[i][j]-heights[i-1][j])/runs[i-1][j]for j in range(m)]for i in range(1,n)]
 steps=[abs(grades[i][j]-grades[i-1][j])for i in range(1,len(grades))for j in range(m)]
 cf=[[100*abs(v[j+1]-v[j])/(off[j+1]-off[j])for j in range(m-1)]for v in heights]
 fill=[heights[i][j]-rows[i]['ground'][j]for i in range(n)for j in range(m)]
 bounds_error=max(max(l-v,v-u,0.)for l,v,u in zip(lower,H,upper))
 edge_error=max(abs(H[k]-H[j])-dd for k,edges in enumerate(links)for j,dd in edges)
 assert bounds_error<1e-7 and edge_error<1e-7 and heights[0]==seam and min(fill)>0. and max(fill)<=.850001
 assert max(abs(x)for v in grades for x in v)<=maxgrade*100+.00001 and all(max(v)<=100*c+.00001 for v,c in zip(cf,crosses))
 return {**result,'complete':True,'max_lane_grade_pct':max(abs(x)for v in grades for x in v),'first_center_grade_pct':grades[0][center],'max_adjacent_grade_change_pp':max(steps),'max_lane_crossfall_pct':max(max(v)for v in cf),'max_post_transition_crossfall_pct':max(max(v)for v,q in zip(cf,rows)if q['s']>=transition),'max_fill_m':max(fill),'min_clearance_m':min(fill),'exact_terminal':True,'native_top_z_by_row':heights,'crossfall_by_row':cf,'grade_by_interval':grades}
candidates=[solve(cap,t,g,tol)for cap,t,g,tol in ((.06,40.,.118,.005),(.06,40.,.119,.005),(.06,40.,.12,.005),(.06,40.,.118,.01),(.06,40.,.119,.01),(.06,40.,.12,.01),(.06,40.,.12,.02),(.06,28.,.119,.01),(.04,40.,.12,.02))]
passed=[q for q in candidates if q['complete']];assert passed
# Prefer genuinely bounded smooth native lane grade with tight incoming derivative and practical fill.
best=min(passed,key=lambda q:(q['max_adjacent_grade_change_pp']+.35*q['incoming_tolerance_pp'],q['max_lane_grade_pct'],q['max_fill_m']))
def interp(o,zs):
 for j,(a,b)in enumerate(zip(off,off[1:])):
  if a-1e-8<=o<=b+1e-8:return zs[j]+(zs[j+1]-zs[j])*(o-a)/(b-a)
 raise ValueError(o)
ov=d['terminal_overlay_render'];Poff=ov['paver_offsets'];Coff=ov['curb_offsets'];p0=ov['paver_z'];c0=ov['curb_z']
pd=[h-interp(o,seam)for o,h in zip(Poff,p0)];cd=[h-interp(o,seam)for o,h in zip(Coff,c0)];assert min(pd)>0. and min(cd)>0.
resultrows=[]
for i,(q,h)in enumerate(zip(rows,best['native_top_z_by_row'])):
 a=min(1.,q['s']/8.);a=a*a*(3-2*a)
 def band(os,d0,after):return [[*xy(i,o),interp(o,h)+(1-a)*v+a*after]for o,v in zip(os,d0)]
 paver=band(Poff,pd,.1125);curbs=band(Coff,cd,.1475)
 if i==0:
  assert max(abs(v[2]-z)for v,z in zip(paver,p0))<1e-8 and max(abs(v[2]-z)for v,z in zip(curbs,c0))<1e-8
 resultrows.append({'s':q['s'],'xy':q['xy'],'t':q['t'],'native_center_z':h[center],'native_top_z_m':h,'native_vertices_xyz':[[*xy(i,o),z]for o,z in zip(off,h)],'ground_z':q['ground'],'support_fill_m':[a-b for a,b in zip(h,q['ground'])],'paver_vertices_xyz':paver,'curb_vertices_xyz':curbs})
# Exact nearest route reference node: X=-18 served, +17 beyond current stage. No junction claimed.
node=min(resultrows,key=lambda q:abs(q['xy'][0]+18.))
out={'status':'OFFLINE_EXPLICIT_NATIVE_ROW_SOLUTION_NOT_BUILT','source_actual_v4_sha256':sha(V4),'source_actual_bands_sha256':sha(BANDS),'source_current_map_sha256':d['current_umap_sha256'],'native_offsets_m':off,'carriageway_m':4.8,'shoulder_m':1.38,'native_min_radius_m':14.,'source_analytic_radius_m':16.,'native_sample_step_cm':100.,'native_max_grade_pct':12.,'native_max_crossfall_pct':18.,'incoming_measured_grade_pct':100*incoming,'solver':{k:v for k,v in best.items()if k not in('native_top_z_by_row','crossfall_by_row','grade_by_interval')},'alternatives':[{k:v for k,v in q.items()if k not in('native_top_z_by_row','crossfall_by_row','grade_by_interval')}for q in candidates],'rows':resultrows,'paver_offsets_m':Poff,'curb_offsets_m':Coff,'crossfall_by_row_pct':best['crossfall_by_row'],'grade_by_interval_pct':best['grade_by_interval'],'scope':'Native explicit 51.74m source plus independent pavers, curb and underfill; no excavation, no construction yet. Needs fresh current occupancy, actual native collision/grade/radius/UV/seam/support/capsule proof. Source-only V4 bands actual exact seam retained. Temporary controlled end barricade required; no permanent connection or traffic turning proof.','residential_R1_nearest_row':{'s':node['s'],'xy':node['xy'],'center_z':node['native_center_z']},'residential_R2_not_reached':True}
dest=R/'docs/w04/chernokorye-hauliers-explicit-rows-v5.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf-8');print('OFFLINE SOLUTION',out['solver'],'R1',out['residential_R1_nearest_row'],'SHA',sha(dest))