"""Read-only fresh actual dense infill windows beside practical uphill spine. No placement/save."""
import unreal as u,json,math,os,hashlib,time
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'and os.environ.get('HOE_C1_SPINE_BRANCH_READONLY')=='1'
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
Q=DOC/'chernokorye-spine-branch-street-recon-v1.json';assert sha(Q)=='B89842276EBDC5860AE160FEA06817B7FC59C5C6FE6336B662522173C0ACDA0C';q=read(Q);i=q
rb=Path(os.environ['HOE_C1_SPINE_BRANCH_REBASELINE_REPORT']);assert rb.parent==D and sha(rb)==os.environ['HOE_C1_SPINE_BRANCH_REBASELINE_SHA'].upper();r=read(rb);assert r['status']=='CONTROLLED_REBASELINE_PASS_NO_PLACEMENT';mapfile=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';assert sha(mapfile)==r['current_map_sha256']
base=Path(r['current_snapshot_path']);assert sha(base)==r['current_snapshot_sha256'];expected=read(base)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_name()=='Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in expected.items()} and len(orig)==r['current_actor_count']
land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;ignore=[a for a in orig if a not in land]
frame=i['frame_cm_yaw'];V=u.Vector;O=V(*frame[:3]);t=math.radians(frame[3]);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def dirty():return ([x.get_path_name()for x in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[x.get_path_name()for x in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
def trace(x,y,ign,cx=False):
 p=at(x,y);rr=u.SystemLibrary.line_trace_single(w,p+V(0,0,18000),p-V(0,0,18000),u.TraceTypeQuery.ECC_VISIBILITY,cx,ign,u.DrawDebugTrace.NONE,True);h=rr[1]if isinstance(rr,tuple)else rr;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return {'label':h[9].get_actor_label(),'z':local(h[5])[2],'xyz':local(h[5])}if h and h[9]else None
def seq(a,b,p):n=max(1,math.ceil((b-a)/p));return [a+(b-a)*j/n for j in range(n+1)]
windows=[{'id':v['name'],'kind':'BOUND_BRANCH_STREET_RECON','bounds':v['window'],'pitch':v['terrain_grid_pitch_m']}for v in q['branches']];assert len(windows)==3
report={'status':'READONLY_CURRENT_SPINE_BRANCH_STREET_SURVEY_NO_PLACEMENT','map_sha256':sha(mapfile),'snapshot_sha256':sha(base),'actor_count':len(orig),'rebaseline_sha256':sha(rb),'frame_cm_yaw':frame,'source_branch_recon_sha256':sha(Q),'rows':[],'no_save':True,'no_placement':True}
by={a.get_actor_label():a for a in orig};rail={}
for n in ('W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'):
 a=by[n];p,e=a.get_actor_bounds(False);rail[n]=[p.x-e.x,p.y-e.y,p.x+e.x,p.y+e.y]
for v in windows:
 x0,x1,y0,y1=v['bounds'];pts=[];occupied=[];missing=[];zs=[]
 for x in seq(x0,x1,v['pitch']):
  for y in seq(y0,y1,v['pitch']):
   g=trace(x,y,ignore);gc=trace(x,y,ignore,True);top=trace(x,y,[]);tc=trace(x,y,[],True)
   rec={'x':x,'y':y,'terrain':info(g),'terrain_complex':info(gc),'top':info(top),'top_complex':info(tc)};pts.append(rec)
   if not g or not gc or g[9]not in land or gc[9]not in land or abs(local(g[5])[2]-local(gc[5])[2])>.035:missing.append([x,y]);continue
   z=local(g[5])[2];zs.append(z)
   if not top or not tc or any(h[9]not in land and abs(local(h[5])[2]-z)>.025 for h in(top,tc)):occupied.append({'xy':[x,y],'top':info(top),'top_complex':info(tc)})
 W=[at(x,y)for x in(x0,x1)for y in(y0,y1)];bb=[min(x.x for x in W),min(x.y for x in W),max(x.x for x in W),max(x.y for x in W)]
 gap=min((math.hypot(max(bb[0]-b[2],b[0]-bb[2],0),max(bb[1]-b[3],b[1]-bb[3],0))/100,n)for n,b in rail.items())
 report['rows'].append({'name':v['id'],'kind':v['kind'],'bounds':v['bounds'],'points':pts,'terrain_range':[min(zs),max(zs)]if zs else None,'missing_count':len(missing),'occupied_count':len(occupied),'occupied':occupied,'actual_rail_margin_m':gap,'fit_not_certified':True})
assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names and sha(mapfile)==report['map_sha256']
out=D/'spine_branch_street_actual_survey.json';assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');u.log('SPINE BRANCH STREET ACTUAL READONLY '+str([(v['name'],v['missing_count'],v['occupied_count'])for v in report['rows']]))