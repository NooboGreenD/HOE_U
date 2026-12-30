"""Read-only actual candidate survey interpolation; no UE imports or map writes. Writes analysis only if invoked."""
import json,csv,math,pathlib,statistics,collections
R=pathlib.Path(r'E:\HOE_5\HOE_U');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');doc=R/'docs/w04';data=json.load(open(D/'lower_posad_stage2_candidate_survey.json'));assert data['missing_terrain']==data['missing_top']==0 and data['pilot_overlap_max_error_cm']==0
G={(v['x'],v['y']):v for v in data['coarse_2m_targeted_1m']};roadrows=collections.defaultdict(list);old=list(csv.DictReader(open(doc/'chernokorye-lower-posad-revised-stage2.csv',encoding='utf-8-sig')))
def H(x,y):
 for pitch in (1,2):
  i=math.floor(x/pitch)*pitch;j=math.floor(y/pitch)*pitch;keys=[(i,j),(i+pitch,j),(i,j+pitch),(i+pitch,j+pitch)]
  if all(k in G for k in keys):
   a=(x-i)/pitch;b=(y-j)/pitch;v=[G[k] for k in keys];weights=[(1-a)*(1-b),a*(1-b),(1-a)*b,a*b];return sum(w*q['terrain']['z'] for w,q in zip(weights,v)),pitch,sorted({q['top']['actor'] for w,q in zip(weights,v) if w>1e-8 and q['top']['actor']!='Landscape' and q['top']['z']-q['terrain']['z']>.05})
 raise ValueError(f'not surveyed {x},{y}')
for q in old:
 if q['kind']=='ROAD_WAYPOINT':roadrows[q['id'].rsplit('_',1)[0]].append((float(q['pilot_x_m']),float(q['pilot_y_m'])))
roads=[]
for name,pts in roadrows.items():
 for i,(A,B) in enumerate(zip(pts,pts[1:])):
  dx,dy=B[0]-A[0],B[1]-A[1];L=math.hypot(dx,dy);u=(dx/L,dy/L);n=(-u[1],u[0]);N=max(2,math.ceil(L));samples=[];hits=set();pitch=1
  for j in range(N+1):
   f=j/N;x=A[0]+f*dx;y=A[1]+f*dy; depths=[]
   for off in (-3.6,-2.4,0,2.4,3.6):
    z,p,h=H(x+n[0]*off,y+n[1]*off);hits.update(h);pitch=max(pitch,p);depths.append(z)
   samples.append(depths)
  maxgrade=max(abs(v[2]-w[2])/(L/N)*100 for v,w in zip(samples,samples[1:]));cross=max(abs(v[0]-v[4])/7.2*100 for v in samples);delta=samples[-1][2]-samples[0][2];roads.append(dict(road=name,segment=i,A=A,B=B,length_m=L,z_start=samples[0][2],z_end=samples[-1][2],mean_grade_pct=delta/L*100,max_local_grade_pct=maxgrade,max_crossfall_pct=cross,max_grid_pitch_m=pitch,top_obstructions=sorted(hits)))
# Full exact rectangle footprints with 1m spacing; rotated local axes. Source mesh front = local -Y.
lots=[]
for q in old:
 if q['kind']!='LOT':continue
 X,Y=float(q['pilot_x_m']),float(q['pilot_y_m']);yaw=float(q['world_house_yaw_deg'])-74.61460876464841;t=math.radians(yaw);u=(math.cos(t),math.sin(t));v=(-u[1],u[0]);W,L=float(q['actual_width_m']),float(q['actual_depth_m']);fam=q['id'][-1];side=int(q['side']);d=2.38 if fam=='A' else 2.66;frontdoor=-5.165 if fam=='A' else -5.515
 pos=lambda a,b:(X+u[0]*a+v[0]*b,Y+u[1]*a+v[1]*b)
 def samples(width,length,cy):
  nx,ny=math.ceil(width),math.ceil(length);return [(a,b,*H(*pos(a,b))) for i in range(nx+1) for j in range(ny+1) for a,b in [(-width/2+width*i/nx,cy-length/2+length*j/ny)]]
 M=samples(W,L,0);court=samples(W,3.5,L/2+1.75);low=min(x[2] for x in M);high=max(x[2] for x in M);floor=high+.055;relief=high-low
 door=pos(d,frontdoor);edge=pos(d,-L/2-(1.7 if side==-1 else 2.4));zdoor=H(*door)[0];zedge=H(*edge)[0];threshold=floor+.20;rise=threshold-zedge;nsteps=max(0,math.ceil(rise/.17));usable=(1.7 if side==-1 else 2.4)-.15;straight_tread=usable/nsteps if nsteps else None;needed=nsteps*.26+1.2;hits=set();[hits.update(x[4]) for x in M+court];hits.update(H(*door)[2]);hits.update(H(*edge)[2]);fillapprox=W*L*(floor-statistics.mean(x[2] for x in M));courtrelief=max(x[2] for x in court)-min(x[2] for x in court)
 lots.append(dict(id=q['id'],root_xy=[X,Y],yaw_world_deg=float(q['world_house_yaw_deg']),width_m=W,depth_m=L,terrain_min=low,terrain_max=high,ground_relief_m=relief,root_z_m=floor,threshold_z_m=threshold,door_xy=door,door_ground_z=zdoor,shoulder_xy=edge,shoulder_ground_z=zedge,entry_rise_m=rise,steps=nsteps,straight_tread_m=straight_tread,required_stair_run_with_landing_m=needed,available_front_run_m=usable,minimum_external_stair_add_m=max(0,needed-usable),estimated_fill_m3=fillapprox,courtyard_relief_m=courtrelief,max_grid_pitch_m=max(x[3] for x in M+court),top_obstructions=sorted(hits),historical_hits=q['conservative_historic_actor_hits']))
result=dict(survey_points=len(G),pilot_overlap_max_error_cm=data['pilot_overlap_max_error_cm'],roads=roads,lots=lots,warning='Interpolated actual grid only, not exact continuous surface; final actual UE traces required at placement. No Z data fabricated.')
with open(doc/'chernokorye-lower-posad-stage2-actual-analysis.json','x',encoding='utf8') as f:json.dump(result,f,indent=2)
for q in roads:print(q['road'],q['segment'],'grade',round(q['max_local_grade_pct'],1),'cross',round(q['max_crossfall_pct'],1),'hits',q['top_obstructions'])
for q in lots:print(q['id'],'Z',round(q['root_z_m'],3),'relief',round(q['ground_relief_m'],3),'rise',round(q['entry_rise_m'],3),'steps',q['steps'],'run',round(q['required_stair_run_with_landing_m'],2),'fill',round(q['estimated_fill_m3'],1),'court',round(q['courtyard_relief_m'],2),'hits',q['top_obstructions'])
