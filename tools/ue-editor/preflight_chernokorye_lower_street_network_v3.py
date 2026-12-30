# Read-only actual current copied map survey. No actor, asset, profile, map save or editor lifecycle changes.
import unreal as u,json,math,os,hashlib
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');P=R/'docs/w04/chernokorye-lower-street-network-v3.json';assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';assert hashlib.sha256(P.read_bytes()).hexdigest().upper()=='A3ABCCF8ED1750D2786441578C4EAD009D9E265FD5ED338743123652F15588D4';plan=json.load(open(P));assert hashlib.sha256((D/'lower_posad_stage2_candidate_survey.json').read_bytes()).hexdigest().upper()==plan['survey_sha256']
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
V=u.Vector;O=V(-2337128.629,-856211.793,3671.268);t=math.radians(74.61460876464841);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
orig=list(sub.get_all_level_actors());names={a.get_name()for a in orig};labels={a.get_actor_label():a for a in orig};assert 'C1Pilot_Street' in labels and 'C1Stage2A_FittedStone' in labels;east=labels['C1Stage2A_FittedStone'];assert east.get_component_by_class(u.StaticMeshComponent).static_mesh.get_name()=='SM_W04_Stage2A_FittedStone';land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;ign=[a for a in orig if a not in land]
def dirty():return [p.get_path_name()for p in list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())]
assert not dirty()
def trace(x,y,ignore,high=180.,low=-180.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),z=local(h[5])[2])if h and h[9]else None
report={'status':'READ_ONLY_CURRENT_MAP_PREFLIGHT','map':w.get_path_name(),'roads':{},'junction_probes':{},'existing_seams':{},'save':False,'placement_authorized':False}
for name,road in plan['roads'].items():
 rows=road['rows'];rr=dict(probes=0,max_frozen_error_m=0.,min_fill_m=999.,max_fill_m=0.,missing=[],obstructions=[],terrain_mismatch=[])
 for i,q in enumerate(rows):
  x,y=q['p'];nx,ny=-q['t'][1],q['t'][0]
  for off,frozen in zip((-3.72,-3.6,-2.4,0,2.4,3.6,3.72),q['ground']):
   X,Y=x+off*nx,y+off*ny;z=q['center']+q['slope']*off;g=trace(X,Y,ign);top=trace(X,Y,[]);rr['probes']+=1
   if not g or g[9] not in land or not top:rr['missing'].append(dict(row=i,xy=[X,Y]));continue
   gz=local(g[5])[2];delta=abs(gz-frozen);rr['max_frozen_error_m']=max(rr['max_frozen_error_m'],delta);fill=z-gz;rr['min_fill_m']=min(rr['min_fill_m'],fill);rr['max_fill_m']=max(rr['max_fill_m'],fill)
   if delta>.10 or fill<-.015 or fill>.85:rr['terrain_mismatch'].append(dict(row=i,xy=[X,Y],terrain=gz,expected=frozen,proposed=z,fill=fill))
   if top[9] not in land and local(top[5])[2]-gz>.05:rr['obstructions'].append(dict(row=i,xy=[X,Y],terrain=gz,top=info(top)))
 report['roads'][name]=rr
# Junction interior samples. West old x=-33 plane is excluded; East starts beyond old tangent plane.
def probe_patch(name,points):
 rr=dict(probes=0,missing=[],obstructions=[],terrain=[])
 for x,y in points:
  g=trace(x,y,ign);top=trace(x,y,[]);rr['probes']+=1
  if not g or g[9] not in land or not top:rr['missing'].append([x,y]);continue
  gz=local(g[5])[2];rr['terrain'].append([x,y,gz]);
  if top[9] not in land and local(top[5])[2]-gz>.05:rr['obstructions'].append(dict(x=x,y=y,terrain=gz,top=info(top)))
 report['junction_probes'][name]=rr
west=[(x+.5,y+.5)for x in range(-53,-33)for y in range(2,19)if (8.8<=y+.5<=16.) or (-46.6<=x+.5<=-39.4 and 2.4<=y+.5<=12.4)or(-40<=x+.5<-33 and 7.1<=y+.5<=18.4)]
probe_patch('WestT',west)
E=plan['east_merge']['existing_cut'];N=plan['east_merge']['center'];A=plan['east_merge']['haul_cut']
pts=[]
for a,b in [(E,N),(A,N)]:
 dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);nx,ny=-dy/L,dx/L
 for i in range(math.ceil(L)):
  f=(i+.5)/math.ceil(L)
  for off in (-3.5,-2.4,0,2.4,3.5):pts.append((a[0]+f*dx+off*nx,a[1]+f*dy+off*ny))
probe_patch('EastMerge',pts)
# Existing accepted terminal seam surfaces on actual road and raised sidewalk. Read both simple/complex and preserve names; exact seam profile is output not assumed frozen terrain.
for name,p,tan,offsets in [('West',(-33.,12.4),(1.,0.),[-5.29,-4.5,-3.6,-2.41,-2.39,0,2.39,2.41,3.6,4.5,5.99]),('East',E,(-.60385768799546,.79709214815401),[-3.59,-3.,-2.41,-2.39,0,2.39,2.41,3.,3.59])]:
 nx,ny=-tan[1],tan[0];rr=[]
 for off in offsets:
  x=p[0]+.025*tan[0]+off*nx;y=p[1]+.025*tan[1]+off*ny;hs=trace(x,y,[]);hc=trace(x,y,[],complex=True);rr.append(dict(offset=off,xy=[x,y],simple=info(hs),complex=info(hc)))
 report['existing_seams'][name]=rr
report['all_current_top_clear']=all(not r['obstructions'] and not r['missing'] and not r['terrain_mismatch']for r in report['roads'].values()) and all(not r['obstructions'] and not r['missing']for r in report['junction_probes'].values());assert not dirty() and {a.get_name()for a in sub.get_all_level_actors()}==names
(D/'lower_street_network_v3_actual_preflight.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('LOWER STREET V3 READONLY',report['all_current_top_clear'],{k:(v['probes'],len(v['obstructions']),len(v['terrain_mismatch']))for k,v in report['roads'].items()})
