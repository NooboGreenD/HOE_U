# Source-only West T + Market 15.89m + independent 10m Hauliers stub; no automatic save.
# Native BuildRoadJunction cannot preserve old source: mandatory suppression. New native road actors + independent exact T patch.
import unreal as u,json,math,os,sys,hashlib,traceback,re
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';P=DOC/'chernokorye-lower-street-network-v3.json';assert hashlib.sha256(P.read_bytes()).hexdigest().upper()=='A3ABCCF8ED1750D2786441578C4EAD009D9E265FD5ED338743123652F15588D4';plan=json.load(open(P));assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ.get('HOE_C1_WEST_T_ACTION','preflight');assert ACTION in ('preflight','assemble','readback');assert hashlib.sha256((D/'lower_posad_stage2_candidate_survey.json').read_bytes()).hexdigest().upper()==plan['survey_sha256']
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def tangent(dx,dy,dz):return V(100*(dx*c-dy*s),100*(dx*s+dy*c),100*dz)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
orig=list(sub.get_all_level_actors());names={a.get_name()for a in orig};labels={a.get_actor_label():a for a in orig};old=labels['C1Pilot_Street'];oldf=labels['C1Pilot_Foundations'];assert G(old,'last_build_valid');assert oldf.get_component_by_class(u.StaticMeshComponent).static_mesh.get_name()=='SM_W04_ManualPilot_StreetscapeV2';assert 'C1Stage2A_EastStreet' in labels and 'C1Stage2A_FittedStone' in labels
old_transforms={a.get_name():tuple(v for x in (a.get_actor_location(),a.get_actor_rotation(),a.get_actor_scale3d())for v in ((x.pitch,x.yaw,x.roll) if hasattr(x,'pitch')else (x.x,x.y,x.z)))for a in orig};existing=[a for a in orig if a.get_actor_label().startswith('C1WestT_')];assert (ACTION=='readback' and len(existing)==4)or(ACTION!='readback' and not existing);land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;ign=[a for a in orig if a not in land];created=[]
def dirty():return [p.get_path_name()for p in list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())]
assert not dirty()
def trace(x,y,ignore,high=180.,low=-180.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),z=local(h[5])[2])if h and h[9]else None
cache={}
def ground(x,y):
 key=(round(x,7),round(y,7))
 if key not in cache:
  h=trace(x,y,ign+created);assert h and h[9]in land,('missing actual Landscape',x,y);cache[key]=local(h[5])[2]
 return cache[key]
profile=G(old,'profile');assert G(profile,'natural_surface') and abs(G(profile,'carriageway_width_cm')-480.)<.01 and abs(G(profile,'left_shoulder_cm')-120.)<.01 and abs(G(profile,'right_shoulder_cm')-120.)<.01
# Struct get_editor_property on actor is a mutable reference. Never mutate accepted source; detach ALL reflected fields.
PROFILE_FIELDS=('carriageway_width_cm','left_shoulder_cm','right_shoulder_cm','crown_crossfall_pct','shoulder_fall_pct','max_shoulder_fit_pct','sample_step_cm','uv_along_tile_cm','uv_across_tile_cm','min_bend_radius_cm','max_grade_pct','left_fence','right_fence','fence_spacing_cm','fence_outset_cm','fence_panel_native_length_cm','natural_surface','natural_clearance_cm','natural_crown_pct','natural_rut_depth_cm','natural_max_crossfall_pct','interrupted_fence_runs','fence_run_length_cm','fence_run_gap_cm','roadside_exclusions','fit_roadside_to_landscape','lamp_base_half_width_cm','road_lamps','lamp_side_mode','lamp_interval_cm','lamp_outset_cm','lamp_arm_positive_y','lamp_emitter_local_cm','lamp_lights','lamp_intensity')
def signature(pr):
 return {k:(tuple((G(q,'start_cm'),G(q,'end_cm'),G(q,'side'))for q in G(pr,k))if k=='roadside_exclusions'else tuple((G(pr,k).x,G(pr,k).y,G(pr,k).z))if k=='lamp_emitter_local_cm'else G(pr,k))for k in PROFILE_FIELDS}
frozen_profile=signature(profile)
def assert_old_profile():
 q=G(old,'profile');assert signature(q)==frozen_profile and G(q,'left_shoulder_cm')==G(q,'right_shoulder_cm')==120.,'Accepted source profile mutated'
def detached_profile():
 q=u.HOERoadProfile()
 for k in PROFILE_FIELDS:
  value=G(profile,k)
  if k=='roadside_exclusions':
   copied=[]
   for item in value:
    x=u.HOERoadsideExclusion()
    for key in ('start_cm','end_cm','side'):S(x,key,G(item,key))
    copied.append(x)
   value=copied
  elif k=='lamp_emitter_local_cm':value=V(value.x,value.y,value.z)
  S(q,k,value)
 assert signature(q)==frozen_profile;assert_old_profile();return q

clear=G(profile,'natural_clearance_cm')/100.;crown=G(profile,'natural_crown_pct')/100.;rut=G(profile,'natural_rut_depth_cm')/100.
def relief(d):
 U=abs(d)/2.4;return 0. if U>=1 else max(0.,2.4*crown*(1-U*U)-rut*max(0.,min(1.,1-abs(U-2/3)*5.))**2)
def roadz(x,y,d):return ground(x,y)+clear+relief(d)
def paverz(x,y):return ground(x,y)+.12
# All original visible road end source remains unchanged. Probe at x=-32.975 (inside old), exact old native offsets + V2 raised sidewalk corners.
seam_old=[]
for off in (-2.39,-1.6,-.8,0,.8,1.6,2.39):
 x,y=-32.975,12.4+off;z=roadz(x,y,off);h=trace(x,y,[a for a in orig if a!=old]);assert h and h[9]==old and abs(local(h[5])[2]-z)<.035,('old native seam',x,y,z,info(h));seam_old.append(dict(kind='road',xy=[x,y],z=z,hit=info(h)))
for y in (7.12,8.06,9.03,9.80,15.0,16.0,17.2,18.38):
 x=-32.975;z=paverz(x,y);h=trace(x,y,[a for a in orig if a!=oldf]);assert h and h[9]==oldf and abs(local(h[5])[2]-z)<.045,('old raised paver seam',x,y,z,info(h));seam_old.append(dict(kind='paver',xy=[x,y],z=z,hit=info(h)))
M='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/';mats={k:u.load_asset(M+'M_W04_Pilot_'+k)for k in ('RoadCobble','SidewalkPaver','FoundationStone')};mats['Curb']=u.load_asset('/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdevCurb/Materials/M_W04_Pilot_CurbStone');assert all(mats.values());assert mats['Curb'] not in (mats['RoadCobble'],mats['SidewalkPaver'])
# Native road starts are exact patch terminal faces. 10m stub only; full 131m alignment deliberately not instantiated.
market=plan['roads']['Market']['rows'];stub=[dict(s=i*.5,p=(-43.,2.4-i*.5),t=(0.,-1.))for i in range(21)];routes={'Market':market,'HauliersStub':stub};assert math.dist(market[0]['p'],(-53.,12.4))<1e-8 and market[0]['t'][0]<-.9999
# Independent paver width: extra .18m beyond existing 1.2m clear shoulder to contain .18m curb; native source width1.38m, no carriageway narrowing.
half=2.4;outer=3.78;curbw=.18;patch=[];walk=[];curbs=[]
def cell(kind,A,B,Z0,Z1):
 q=dict(kind=kind,A=A,B=B,z0=Z0,z1=Z1);(curbs if kind=='Curb' else patch).append(q)
def interp(a,b,t):return [(1-t)*x+t*y for x,y in zip(a,b)]
def strip(kind,rows,zfun):
 for A,B in zip(rows,rows[1:]):
  assert len(A)==len(B)
  for i in range(len(A)-1):
   p,q=A[i:i+2],B[i:i+2];cell(kind,p,q,[zfun(*v)for v in p],[zfun(*v)for v in q])
def split(a,b,n):return [a+(b-a)*i/n for i in range(n+1)]
# Robust exact shared rows: no 2.5cm sliver stations. Planar ramp clearance depends on a single longitudinal axis.
def partition(fixed,step=.55):
 out=[];fixed=sorted(set(fixed))
 for a,b in zip(fixed,fixed[1:]):out+=split(a,b,max(1,math.ceil((b-a)/step)))[:-1]
 return out+[fixed[-1]]
xs=partition([-53.,-48.28,-46.78,-45.6,-45.4,-44.6,-44.1,-43.8,-43.,-42.2,-41.9,-41.4,-40.6,-40.4,-39.22,-37.72,-33.]);ys=partition([2.4,6.3,7.8,10.]);assert min(b-a for a,b in zip(xs,xs[1:]))>=.199 and min(b-a for a,b in zip(ys,ys[1:]))>=.25
strip('Road',[[(x,12.4+d)for d in (-2.4,-1.6,-.8,0,.8,1.6,2.4)]for x in xs],lambda x,y:roadz(x,y,y-12.4))
strip('Road',[[(x,y)for x in (-45.4,-44.6,-43.8,-43.,-42.2,-41.4,-40.6)]for y in ys],lambda x,y:ground(x,y)+clear+relief(x+43.)*min(1.,max(0.,(10.-y)/2.)))
# Main north crossing core 2.2m flush, 1.5m longitudinal 7.5% fall either side. Entire width ramps together (no twisted bilinear apron).
def outerN(x):return 16.18+(18.4-16.18)*max(0.,(x+40.)/7.)
def outerS(x):return 8.62+(7.1-8.62)*max(0.,(x+40.)/7.)
def profrow(x,a,b):return [(x,a+(b-a)*i/3)for i in range(4)]
def cap(v):return max(0.,min(1.,v))
def rampN(x,y):
 d=max(-44.1-x,0.,x+41.9);return ground(x,y)+clear+(.12-clear)*cap(d/1.5)
strip('Paver',[profrow(x,14.8,outerN(x))for x in xs],rampN)
# Flush corner squares share both road boundary and connected sidewalk exact heights, approach ramp 1.5m.
def rampW(x,y):return ground(x,y)+clear+(.12-clear)*cap((-46.78-x)/1.5)
def rampE(x,y):return ground(x,y)+clear+(.12-clear)*cap((x+39.22)/1.5)
def rampS(x,y):return ground(x,y)+clear+(.12-clear)*cap((7.8-y)/1.5)
strip('Paver',[profrow(x,8.62,10.)for x in xs if x<=-46.78+1e-8],rampW)
strip('Paver',[profrow(x,outerS(x),10.)for x in xs if x>=-39.22-1e-8],rampE)
for left,right in ((-46.78,-45.4),(-40.6,-39.22)):
 strip('Paver',[[(x,y)for x in split(left,right,3)]for y in ys],rampS)
# Separate curb follows full-height paver only, not lowered crossing or corner apron; no curb across T opening.
def curb_segment(a,b,norm):
 L=math.dist(a,b);nn=max(1,math.ceil(L/.5))
 for i in range(nn):
  A=interp(a,b,i/nn);B=interp(a,b,(i+1)/nn);AA=[A,[A[0]+curbw*norm[0],A[1]+curbw*norm[1]]];BB=[B,[B[0]+curbw*norm[0],B[1]+curbw*norm[1]]];cell('Curb',AA,BB,[ground(*v)+.155 for v in AA],[ground(*v)+.155 for v in BB])
for a,b in [((-53,14.8),(-45.6,14.8)),((-40.4,14.8),(-33,14.8)),((-53,10),(-48.28,10)),((-37.72,10),(-33,10))]:curb_segment(a,b,(0,1 if a[1]>12.4 else -1))
curb_segment((-45.4,2.4),(-45.4,6.3),(-1,0));curb_segment((-40.6,2.4),(-40.6,6.3),(1,0))
# Roadside paver/curb follow new native road at exact endpoints; pavers are deliberate raised surface over native shoulder, no cart lane overlap.
for key,rows in routes.items():
 for side in (-1,1):
  rr=[]
  for i,q in enumerate(rows):
   x,y=q['p'];dx,dy=q['t'];n=(-dy*side,dx*side);rr.append([(x+n[0]*d,y+n[1]*d)for d in (half,half+(outer-half)/3,half+2*(outer-half)/3,outer)])
  strip('Paver',rr,paverz)
  # Segment near dead-end remains open for later continuation; no curb across terminal face.
  for i,(A,B)in enumerate(zip(rr,rr[1:])):
   a,b=A[0],B[0];n=((A[-1][0]-a[0])/(outer-half),(A[-1][1]-a[1])/(outer-half));n2=((B[-1][0]-b[0])/(outer-half),(B[-1][1]-b[1])/(outer-half));AA=[a,[a[0]+curbw*n[0],a[1]+curbw*n[1]]];BB=[b,[b[0]+curbw*n2[0],b[1]+curbw*n2[1]]];cell('Curb',AA,BB,[ground(*v)+.155 for v in AA],[ground(*v)+.155 for v in BB])
# Exact actual ground/obstruction screen on new geometry and source routes. Do not waive on a stale empty frozen surface.
report=dict(action=ACTION,seam_old=seam_old,market_length=market[-1]['s'],hauliers_stub_length=stub[-1]['s'],source_count=2,patch_count=len(patch),curb_count=len(curbs),probes=0,max_surface_fill=0.,min_surface_fill=999.,native_junction_used=False,native_junction_reason='API requires source suppression; preserve accepted C1Pilot_Street unchanged')
def qpt(q,a,b):
 A,B=q['A'],q['B'];return [(1-a)*A[0][i]+(a-b)*B[0][i]+b*B[1][i] if a>=b else (1-b)*A[0][i]+a*B[1][i]+(b-a)*A[1][i] for i in (0,1)]
def qz(q,a,b):
 # same two-triangle diagonal as authored quad; no bilinear approximation on nonplanar cells
 z0,z1=q['z0'],q['z1'];return (1-a)*z0[0]+(a-b)*z1[0]+b*z1[1] if a>=b else (1-b)*z0[0]+a*z1[1]+(b-a)*z0[1]
if ACTION!='readback':
 for q in patch+curbs:
  for a,b in ((.5,.5),(.1,.2),(.9,.8)):
   x,y=qpt(q,a,b);z=qz(q,a,b);g=ground(x,y);h=trace(x,y,[]);fill=z-g;assert h and h[9]in land or h and abs(local(h[5])[2]-g)<.05,('new geometry intersects actual actor',q['kind'],x,y,info(h));assert -.015<=fill<=.30,('actual surface fit',q['kind'],x,y,fill);report['probes']+=1;report['max_surface_fill']=max(report['max_surface_fill'],fill);report['min_surface_fill']=min(report['min_surface_fill'],fill)
 for key,rows in routes.items():
  for q in rows:
   x,y=q['p'];nx,ny=-q['t'][1],q['t'][0]
   for off in (-outer,-2.4,0,2.4,outer):
    p=(x+nx*off,y+ny*off);g=ground(*p);h=trace(*p,[]);assert h and (h[9]in land or abs(local(h[5])[2]-g)<.05),('new native road actual obstruction',key,p,info(h))
 assert not dirty() and {a.get_name()for a in sub.get_all_level_actors()}==names
 (D/'manual_west_t_preflight.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('WEST T PREFLIGHT PASS',report['probes'])
# Readback/assembly physical proof. Helper called after actual Slate ticks from root wrapper.
def verify():
 assert_old_profile();actors={a.get_actor_label():a for a in sub.get_all_level_actors()};surface=actors['C1WestT_Surface'];curb=actors['C1WestT_Curbs'];native={k:actors['C1WestT_'+k]for k in routes};checks=[]
 # Exact authored LOD0 proof, with NO_NANITE configured before the helper ever builds the new meshes.
 expected=report.get('authored_triangles') if ACTION!='readback'else json.load(open(D/'manual_west_t_saved.json'))['proof']['authored_triangles'];assert expected
 actual={k:a.get_component_by_class(u.StaticMeshComponent).static_mesh.get_num_triangles(0) for k,a in [('Surface',surface),('Curbs',curb)]};report['actual_lod0_triangles']=actual;assert actual==expected,('LOD0 triangle loss',expected,actual)
 def union(Q,x,y):
  hits=[]
  for i,q in enumerate(Q):
   xy=[q['A'][0],q['B'][0],q['B'][1],q['A'][1]];zz=[q['z0'][0],q['z1'][0],q['z1'][1],q['z0'][1]]
   if not(min(v[0]for v in xy)-1e-8<=x<=max(v[0]for v in xy)+1e-8 and min(v[1]for v in xy)-1e-8<=y<=max(v[1]for v in xy)+1e-8):continue
   for j,inds in enumerate(((0,1,2),(0,2,3))):
    a,b,c=[xy[k]for k in inds];den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
    if abs(den)<1e-10:continue
    U=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den;V=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den;W=1-U-V
    if min(U,V,W)>=-1e-7:hits.append(dict(cell=i,triangle=j,kind=q['kind'],z=sum(t*zz[k]for t,k in zip((U,V,W),inds)),vertices=[[*xy[k],zz[k]]for k in inds],barycentric=[U,V,W]))
  return sorted(hits,key=lambda z:z['z'],reverse=True)
 def detail(h):
  if not h:return None
  return dict(actor=h[9].get_actor_label()if h[9]else None,impact_xyz=list(local(h[5])),normal=str(h[6]))
 def surface_probe(Q,idx,q,a,b,target=None):
  actor=curb if q['kind']=='Curb'else surface;x,y=qpt(q,a,b)if target is None else target;z=qz(q,a,b);U=union(Q,x,y);assert U,('authored triangle missing',idx,x,y);expected=U[0]['z'];rec=dict(kind=q['kind'],cell=idx,xy=[x,y],z=expected,authored_expected=z,union=U);checks.append(rec);report['surface_records']=checks
  if target is None:assert abs(expected-z)<1e-5,('authored overlap or folded face',rec)
  only=[a for a in sub.get_all_level_actors()if a!=actor];hs=trace(x,y,only,expected+.20,expected-.20);hc=trace(x,y,only,expected+.20,expected-.20,True);rec['simple']=detail(hs);rec['complex']=detail(hc);assert all(h and h[9]==actor and abs(local(h[5])[2]-expected)<.035 for h in(hs,hc)),('exact physical new surface',rec)
 for Q in (patch,curbs):
  for i,q in enumerate(Q):
   for a,b in ((.5,.5),(.30,.15),(.70,.85)):surface_probe(Q,i,q,a,b)
 # Original failure coordinate remains separately tested, not bypassed by changed triangle stations.
 target=(-45.63,9.7625);U=union(patch,*target);assert U and U[0]['kind']=='Paver';surface_probe(patch,U[0]['cell'],patch[U[0]['cell']],.5,.5,target);report['original_failure_coordinate_retested']=True
 # Both sides of three exact arm seam rows, no source duplicate within T patch and no junction mesh beyond seam.
 seams=[]
 for key,cut,toward,other in [('Old',(-33.,12.4),(1.,0.),old),('Market',(-53.,12.4),(-1.,0.),native['Market']),('HauliersStub',(-43.,2.4),(0.,-1.),native['HauliersStub'])]:
  nx,ny=-toward[1],toward[0]
  for off in (-2.3,-1.6,0,1.6,2.3):
   x,y=cut[0]+off*nx,cut[1]+off*ny;inside=(x-.025*toward[0],y-.025*toward[1]);outside=(x+.025*toward[0],y+.025*toward[1]);hi=trace(*inside,[a for a in sub.get_all_level_actors()if a!=surface]);ho=trace(*outside,[a for a in sub.get_all_level_actors()if a!=other]);assert hi and ho and abs(local(hi[5])[2]-local(ho[5])[2])<.045,('arm seam collision',key,off,info(hi),info(ho));assert not trace(*outside,[a for a in sub.get_all_level_actors()if a!=surface],local(ho[5])[2]+.2,local(ho[5])[2]-.2) and not trace(*inside,[a for a in sub.get_all_level_actors()if a!=other],local(hi[5])[2]+.2,local(hi[5])[2]-.2);seams.append(dict(arm=key,offset=off,inward=info(hi),outward=info(ho)))
  if key!='Old':assert G(other,'last_build_valid') and G(other.survey_road(False),'valid')
 # Exact paver seam samples, separate from carriageway collision and not in curb footprint.
 paver_seams=[]
 for key,cut,toward,other in [('Old',(-33.,12.4),(1.,0.),oldf),('Market',(-53.,12.4),(-1.,0.),surface),('HauliersStub',(-43.,2.4),(0.,-1.),surface)]:
  nx,ny=-toward[1],toward[0]
  for off in (-3.5,-3.,3.,3.5):
   x,y=cut[0]+off*nx,cut[1]+off*ny;inside=(x-.025*toward[0],y-.025*toward[1]);outside=(x+.025*toward[0],y+.025*toward[1]);hi=trace(*inside,[a for a in sub.get_all_level_actors()if a!=surface]);ho=trace(*outside,[a for a in sub.get_all_level_actors()if a!=other]);assert hi and ho and abs(local(hi[5])[2]-local(ho[5])[2])<.045,('paver seam collision',key,off,info(hi),info(ho));paver_seams.append(dict(arm=key,offset=off,inward=info(hi),outward=info(ho)))
 report['paver_seams']=paver_seams
 # Open carriageway center paths, verify capsule at each actual ground-relative row, no curb across mouth.
 capsule=[]
 for key,pts in [('through',[(-52,12.4),(-43,12.4),(-34,12.4)]),('south_to_market',[(-43,3.4),(-43,9.2),(-44.5,11),(-47,12.4),(-52,12.4)]),('south_to_old',[(-43,3.4),(-43,9.2),(-41.5,11),(-39,12.4),(-34,12.4)])]:
  for a,b in zip(pts,pts[1:]):
   def pos(p):h=trace(*p,[]);assert h;return at(*p,local(h[5])[2]+1.12)
   z=u.SystemLibrary.capsule_trace_single(w,pos(a),pos(b),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=z[1]if isinstance(z,tuple)else z;assert not(h and h.to_tuple()[0]),('open route capsule',key,a,b,info(h.to_tuple()));capsule.append(key)
 assert_old_profile();report.update(surface_records=checks,arm_seams=seams,clear_route_capsules=len(capsule),native_road_sources=2,full_hauliers_created=False,old_profile_exact=True,old_shoulder_cm=120.,new_shoulder_cm=138.)
if ACTION=='readback':verify();assert not dirty()and {a.get_name()for a in sub.get_all_level_actors()}==names;(D/'manual_west_t_saved_readback.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('WEST T SAVED READBACK PASS')
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_WEST_T_OWNER_APPROVED')=='1' and os.environ.get('HOE_C1_WEST_T_RAIL_EXCLUSION_VERIFIED')=='1' and os.environ.get('HOE_C1_WEST_T_DEFER_VERIFY')=='1'
 sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base;base.MESH_DIR='/Game/HOE/World/West/Chernokorye/RebuildPilot/WestT';assert not u.EditorAssetLibrary.does_asset_exist(base.MESH_DIR+'/SM_W04_WestT_Surface') and not u.EditorAssetLibrary.does_asset_exist(base.MESH_DIR+'/SM_W04_WestT_Curbs')
 tag=u.Name('C1_Rebuild_WestT_20261230')
 def mark(a,k):created.append(a);a.set_actor_label('C1WestT_'+k);a.set_folder_path('C1 Rebuild/03 West T Market');S(a,'tags',[tag]);return a
 def native_road(key,rows):
  p=rows[0]['p'];res=u.HOEForgeboxRoadSectionAuthoring.create_road_profile(u.HOERoadProfileKind.COBBLED_INTERCITY,at(*p,ground(*p)));a=res[0]if isinstance(res,tuple)else res;assert a;mark(a,key);S(a,'rebuild_on_construction',False);sp=G(a,'path_spline');sp.clear_spline_points(False)
  zz=[ground(*q['p'])for q in rows];
  for i,q in enumerate(rows):
   x,y=q['p'];dx,dy=q['t'];arr=max(.01,q['s']-rows[i-1]['s'])if i else rows[1]['s']-q['s'];dep=max(.01,rows[i+1]['s']-q['s'])if i+1<len(rows)else arr;gr=(zz[min(i+1,len(rows)-1)]-zz[max(i-1,0)])/(rows[min(i+1,len(rows)-1)]['s']-rows[max(i-1,0)]['s']);sp.add_spline_point(at(x,y,zz[i]),u.SplineCoordinateSpace.WORLD,False);sp.set_spline_point_type(i,u.SplinePointType.CURVE_CUSTOM_TANGENT,False);sp.set_tangents_at_spline_point(i,tangent(dx*arr,dy*arr,gr*arr),tangent(dx*dep,dy*dep,gr*dep),u.SplineCoordinateSpace.WORLD,False)
  sp.update_spline();p=detached_profile();S(p,'left_shoulder_cm',138.);S(p,'right_shoulder_cm',138.);S(p,'left_fence',False);S(p,'right_fence',False);S(p,'road_lamps',False);assert_old_profile();S(a,'profile',p);S(a,'terrain_fit',G(old,'terrain_fit'));assert signature(G(a,'profile'))==signature(p);assert_old_profile()
  for k in ('carriageway_material','left_shoulder_material','right_shoulder_material'):S(a,k,mats['RoadCobble'])
  a.rebuild_road();assert G(a,'last_build_valid'),G(a,'generation_status');assert G(a.survey_road(False),'valid');assert_old_profile();assert G(G(a,'profile'),'left_shoulder_cm')==G(G(a,'profile'),'right_shoulder_cm')==138.;return a
 def mesh_actor(key,qs):
  mesh=base.Mesh(37);edge_faces={}
  for q in qs:
   mat=q['kind'];xy=[q['A'][0],q['B'][0],q['B'][1],q['A'][1]];z=[q['z0'][0],q['z1'][0],q['z1'][1],q['z0'][1]];v=[tuple(100*k for k in(*p,h))for p,h in zip(xy,z)];cen=(sum(p[0]for p in v)/4,sum(p[1]for p in v)/4,min(p[2]for p in v)-100)
   for tri in ((0,1,2),(0,2,3)):mesh.face(mat,[v[i]for i in tri],cen)
   if mat!='Curb':
    for i,j in ((0,1),(1,2),(2,3),(3,0)):
     k=tuple(sorted((tuple(round(x,6)for x in xy[i]),tuple(round(x,6)for x in xy[j]))));edge_faces.setdefault(k,[]).append((v[i],v[j],cen))
   if mat=='Curb':
    v+=[(p[0],p[1],p[2]-14.)for p in v]
    for tri in ((0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0),(4,7,6,5)):mesh.face(mat,[v[i]for i in tri],(cen[0],cen[1],cen[2]+93.))
  # Terrain-contact stone toe only on exposed edges (shared equal-height interior seams have no extra face).
  for records in edge_faces.values():
   if len(records)!=1:continue
   a,b,cen=records[0];A=(a[0],a[1],100*(ground(a[0]/100,a[1]/100)-.04));B=(b[0],b[1],100*(ground(b[0]/100,b[1]/100)-.04));mesh.face('Stone',[a,b,B,A],(cen[0],cen[1],cen[2]+100))
  assert u.EditorAssetLibrary.make_directory(base.MESH_DIR) or u.EditorAssetLibrary.does_directory_exist(base.MESH_DIR);name='SM_W04_WestT_'+key;report.setdefault('authored_triangles',{})[key]=sum(len(p[3])for p in mesh.parts.values());base.NO_NANITE=tuple(base.NO_NANITE)+(name,);dyn,slots=base.to_dynamic(mesh);sm=base.write_static_mesh(name,dyn,{'Road':mats['RoadCobble'],'Paver':mats['SidewalkPaver'],'Curb':mats['Curb'],'Stone':mats['FoundationStone']},slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);n=ed.get_nanite_settings(sm);S(n,'enabled',False);ed.set_nanite_settings(sm,n,True);ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);a=mark(sub.spawn_actor_from_class(u.StaticMeshActor,O,u.Rotator(yaw=YAW)),key);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(sm);comp.set_collision_profile_name('BlockAll');return a
 try:
  for key,rows in routes.items():native_road(key,rows)
  mesh_actor('Surface',patch);mesh_actor('Curbs',curbs)
  def finish_physical_checks():
   try:verify();assert names.issubset({a.get_name()for a in sub.get_all_level_actors()});assert all(tuple(v for x in (a.get_actor_location(),a.get_actor_rotation(),a.get_actor_scale3d())for v in ((x.pitch,x.yaw,x.roll) if hasattr(x,'pitch')else (x.x,x.y,x.z)))==old_transforms[a.get_name()] for a in orig);report['assembled_unsaved']=True;(D/'manual_west_t_assembled_unsaved.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('WEST T ASSEMBLED UNSAVED PASS')
   except Exception:
    (D/'manual_west_t_error.json').write_text(json.dumps(dict(report=report,trace=traceback.format_exc()),indent=2),encoding='utf8')
    for a in reversed(created):sub.destroy_actor(a)
    raise
  print('WEST T CREATED UNSAVED AWAIT ROOT DEFERRED PHYSICAL CHECK')
 except Exception:
  for a in reversed(created):sub.destroy_actor(a)
  raise
