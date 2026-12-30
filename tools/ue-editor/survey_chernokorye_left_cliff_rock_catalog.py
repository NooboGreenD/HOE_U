"""Read-only existing project rock catalog and left cliff placement reserve survey.
No terrain edit, no spawn or save. Current city map only.
"""
import unreal as u,os,json,math,hashlib
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');ROOT=Path(r'E:/HOE_5/HOE_U');FILE=ROOT/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
assert os.environ.get('HOE_C1_LEFT_CLIFF_SURVEY')=='1' and os.environ['HOE_C1_LEFT_CLIFF_MAP']==MAP
OUT=Path(os.environ['HOE_C1_LEFT_CLIFF_REPORT']);assert OUT.parent==D and not OUT.exists()
old=H(FILE);assert old==os.environ['HOE_C1_LEFT_CLIFF_EXPECTED_SHA256'].upper()
S=D/'ActualCliffEstate-20261230_050958.json';assert H(S)=='E894541E1AD68A9364DD8AA343B92B30EDAACFD0E61EF5D5CCC0AD1F70DFBEBD'
C=json.loads(S.read_text())['frame_cm_yaw'];co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));V=u.Vector
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();labels=sorted(a.get_actor_label() for a in actors);assert len(actors)==int(os.environ['HOE_C1_LEFT_CLIFF_EXPECTED_ACTORS'])
for n in ('StreetSpline_Test2','C1_Rebuild_WallSegment_01_18m','C1_Rebuild_WallSegment_02_BackWest_18m','C1_Rebuild_WallSegment_03_Northwest_18m','C1_TemporaryManorBlockout_GreatHall','C1Intermediate_PublicPedestrianSpine'):assert labels.count(n)==1
land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land;ignore=[a for a in actors if a not in land]
def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(v):
 x=(v.x-C[0])/100;y=(v.y-C[1])/100;return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
def hit(x,y,ig):
 p=world(x,y);q=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ig,u.DrawDebugTrace.NONE,True)
 h=q[1] if isinstance(q,tuple)else q;t=h.to_tuple() if h else None
 if not t or not t[0]:return None
 c=t[10];a=c.get_owner() if c else None
 return {'z':(t[5].z-C[2])/100,'label':a.get_actor_label()if a else None,'component':c.get_name()if c else None}
def pt(x,y):return {'x':x,'y':y,'terrain':hit(x,y,ignore),'top':hit(x,y,[])}
def steps(a,b,s):
 n=max(1,math.ceil((b-a)/s));return [a+(b-a)*i/n for i in range(n+1)]
# Six deliberately clustered visible outcrops, not random coverage. Max footprint
# circles include scale/rotation/clearance; any overlap with old actor or corridor rejects.
P=[
 {'id':'CrestMajor','xy':[43.,83.],'target_width_m':10.,'reserve_radius_m':7.,'yaw_local':24.,'group':'UpperCrest'},
 {'id':'CrestJoint','xy':[52.,94.],'target_width_m':8.,'reserve_radius_m':5.5,'yaw_local':35.,'group':'UpperCrest'},
 {'id':'CrestScree','xy':[59.,104.],'target_width_m':6.,'reserve_radius_m':4.5,'yaw_local':42.,'group':'UpperCrest'},
 {'id':'LeftCombMajor','xy':[72.,105.],'target_width_m':10.,'reserve_radius_m':7.,'yaw_local':19.,'group':'LeftComb'},
 {'id':'LeftCombJoint','xy':[85.,114.],'target_width_m':8.,'reserve_radius_m':5.5,'yaw_local':33.,'group':'LeftComb'},
 {'id':'LeftCombScree','xy':[100.,124.],'target_width_m':7.,'reserve_radius_m':5.,'yaw_local':46.,'group':'LeftComb'},
]
rows=[]
for q in P:
 x,y=q['xy'];r=q['reserve_radius_m'];p=[pt(X,Y)for X in steps(x-r,x+r,.75)for Y in steps(y-r,y+r,.75)if math.hypot(X-x,Y-y)<=r+.001];z=[j['terrain']['z']for j in p if j['terrain']];top={}
 for j in p:
  k=j['top']['label']if j['top']else 'NO_HIT';top[k]=top.get(k,0)+1
 rows.append(dict(q,points=p,count=len(p),missing=len(p)-len(z),terrain_range=[min(z),max(z)]if z else None,top_counts=top))
# Original purpose-built city rim and crags are audited, not placed blindly:
# whole-world origins or old multi-element shells may be incompatible.
ASSETS=[
 '/Game/HOE/World/West/Chernokorye/Rim/SM_RimCliff',
 '/Game/HOE/World/West/Violet/SM_W06_CrownCrags',
 '/Game/HOE/World/West/Watershed/SM_W03_ReliquaryRocks',
 '/Game/HOE/World/West/Zasevye/SM_W04_Ore_faultstone',
 '/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Meshes/SM_RiverBankArt_Boulder',
 '/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Meshes/SM_RiverBankArt_Shelf',
 '/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Meshes/SM_RiverBankArt_Shard',
 '/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_Rock_A',
 '/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_Rock_B',
]
cat=[]
for p in ASSETS:
 m=u.load_asset(p);assert isinstance(m,u.StaticMesh),(p,m);bb=m.get_bounding_box();bounds=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]]
 mats=[]
 for q in m.get_editor_property('static_materials'):
  mat=q.get_editor_property('material_interface');mats.append({'slot':str(q.get_editor_property('material_slot_name')),'material':mat.get_path_name()if mat else None})
 cat.append({'asset':p,'bounds_cm':bounds,'extent_m':[(b-a)/100 for a,b in zip(*bounds)],'lod0_triangles':m.get_num_triangles(0),'materials':mats})
# Existing actual non-collision assets and physical actor reservations: broad world AABB is conservative.
# Include any actor box that overlaps the six reserves, not just downward collision hits.
near=[]
for a in actors:
 if a in land:continue
 try:
  origin,extent=a.get_actor_bounds(False);loc=local(origin);r=math.hypot(extent.x,extent.y)/100
  if any(math.dist(loc[:2],q['xy'])<=r+q['reserve_radius_m']+2 for q in P):
   near.append({'label':a.get_actor_label(),'class':a.get_class().get_path_name(),'center_c1':loc,'world_aabb_extent_cm':[extent.x,extent.y,extent.z],'conservative_xy_radius_m':r})
 except Exception:pass
assert H(FILE)==old and sorted(a.get_actor_label()for a in sub.get_all_level_actors())==labels
OUT.write_text(json.dumps({'scope':'READONLY_CURRENT_LEFT_CLIFF; check actual existing rock assets and selected reserves, no placement','map':MAP,'map_sha256':old,'actor_count':len(actors),'frame_cm_yaw':C,'reserves':rows,'rock_catalog':cat,'near_actor_aabb':near},indent=2),encoding='utf8')
print('HOE LEFT CLIFF ROCK CATALOG READONLY COMPLETE',len(rows),sum(q['count']for q in rows),len(cat),str(OUT))

