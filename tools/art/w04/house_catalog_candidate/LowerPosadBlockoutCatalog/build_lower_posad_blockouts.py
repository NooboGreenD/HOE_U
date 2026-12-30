"""Source-only lower-posad blockouts; no export until authorized CPU slot. Not final detailed houses."""
import bpy as b,math,json,sys
from pathlib import Path
ROOT=Path(__file__).parent
sys.path[:0]=[str(ROOT.parent/'DenseRowKit'),str(ROOT.parent/'VariedPosadKit')]
import build_dense_houses as h
from build_core import Mesh,col
from build_varied_posad import merge
# Code, type, frontage, depth, storeys, roof shape, rise, lime, roof material, entry fraction, shop width, exposed end, passage.
CAT=[
 ('E6','NarrowGabledResidence',7.2,10.4,2,'front_gable',2.95,'W04_Lime','W04_Slate',-.27,0,False,False),
 ('F7','TallArtisanHome',8.6,12.8,3,'front_gable',3.3,'W04_LimeWarm','W04_Tile',.29,2.18,False,False),
 ('G8','LongCoachHouse',10.8,13.2,2,'catslide',3.0,'W04_LimeWarm','W04_Tile',.30,2.70,False,False),
 ('H9','LowCornerResidence',11.6,11.6,2,'hipped',2.25,'W04_Lime','W04_Slate',-.27,0,True,False),
 ('J10','CarriagePassageHouse',7.6,14.0,2,'ridge_x',2.75,'W04_LimeWarm','W04_Slate',.27,0,False,True),
 ('K11','LowGardenHome',9.8,11.0,1,'catslide',2.35,'W04_Lime','W04_Tile',.10,0,False,False),
]
F0=.20;ST=3.10;ASH='W04_Ashlar'; OAK='W04_OakDark'
def prism(m,v,d,mat):
 n=len(v);m.add(v+[(x+d[0],y+d[1],z+d[2])for x,y,z in v],[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,(i+1)%n,(i+1)%n+n,i+n)for i in range(n)],mat)
def roof(sh,m,W,D,E,r,kind,mat,finish):
 x0,x1=-W/2,W/2;y0,y1=-D/2-.20,D/2+.20;H=E+r
 def face(v):prism(m,v,(0,0,-.12),mat)
 if kind=='front_gable':
  for s in(-1,1):
   yy=s*D/2;prism(sh,[(x0,yy,E),(x1,yy,E),(0,yy,H)],(0,-s*.31,0),finish)
   face([(s*x1,y0,E),(s*x1,y1,E),(0,y1,H),(0,y0,H)])
 elif kind=='hipped':
  a=(x0,y0,E);bb=(x1,y0,E);c=(x1,y1,E);d=(x0,y1,E);r0=(-W*.24,0,H);r1=(W*.24,0,H)
  for v in([a,bb,r1,r0],[bb,c,r1],[c,d,r0,r1],[d,a,r0]):face(v)
 else:
  ridge=-D*.14 if kind=='catslide' else 0
  back=E+.40 if kind=='catslide' else E
  for s in(-1,1):
   xx=s*(W/2-.29);v=[(xx,-D/2,E),(xx,-D/2,back),(xx,ridge,H),(xx,D/2,E)]
   if back==E:v.pop(1)
   prism(sh,v,(s*.29,0,0),finish)
  face([(x0,y0,back),(x1,y0,back),(x1,ridge,H),(x0,ridge,H)])
  face([(x0,y1,E),(x1,y1,E),(x1,ridge,H),(x0,ridge,H)])
 for s in(-1,1):m.box(OAK,(0,s*(D/2+.08),E-.055),(W,.10,.15))
 # Simple chimney and roof silhouette, not full tile geometry.
 m.box(ASH,(W*.23,-D*.16,H-.76),(.61,.67,2.02));m.box(ASH,(W*.23,-D*.16,H+.28),(.78,.83,.14))
 return H+.35
def portal(m,x,y,z,w,hg):
 # All stone trim outside the rectangular structural aperture; no false narrow visual door.
 for X in(x-w/2-.075,x+w/2+.075):m.box(ASH,(X,y,z+hg/2),(.15,.16,hg))
 m.box(ASH,(x,y,z+hg+.075),(w+.30,.19,.15))
def build(spec):
 code,kind,W,D,N,rk,rise,finish,roofmat,doorfrac,shop,exposed,passage=spec
 ID='SM_W04_PosadBlockout_'+code+'_'+kind;c=col(ID);E=F0+N*ST
 sh=Mesh();tr=Mesh();gl=Mesh();ro=Mesh();fl=Mesh();doors=[];voids=[]
 for s in(-1,1):
  Y=s*D/2;front=s>0;dx=doorfrac*W if front else (.28*W if passage else -.28*W);opens=[]
  def add(x,w,z0,z1,k):
   q=(x-w/2,x+w/2,z0,z1);opens.append(q);voids.append({'axis':'Y','side':s,'box':q,'kind':k})
  def win(x,z,w,hg):
   add(x,w,z-hg/2,z+hg/2,'window');h.trim_window(tr,gl,x,Y-s*.04,z,w,hg,False)
  add(dx,1.10,F0,F0+2.24,'pedestrian door');portal(tr,dx,Y,F0,1.1,2.24)
  doors.append(h.door(ID+'_Door'+('Front'if front else'Rear'),dx,s*(D/2-.085),F0,1.05,2.195,c))
  if passage:
   px=-W/2+.31+1.20;add(px,2.40,0.,2.60,'carriage through passage');portal(tr,px,Y,0,2.4,2.6)
  elif front and shop:
   xx=-W*.17;add(xx,shop,F0,F0+2.48,'open shop/service bay');portal(tr,xx,Y,F0,shop,2.48)
  else:win(-.26*W if dx>0 else .22*W,1.55,min(1.62,W*.20),1.38)
  for i in range(1,N):
   fractions={
    'E6':[-.25,.18],'F7':[-.30,-.04,.29] if i==1 else[-.26,.14],
    'G8':[-.31,.03,.29],'H9':[-.31,-.02,.28],'J10':[-.28,.08,.28]
   }[code] if front else ([-.25,.25] if W<9 else[-.29,0,.29])
   for j,frac in enumerate(fractions):win(frac*W,F0+i*ST+1.52,min(1.26,W*.16),1.38 if j%2 else 1.53)
  h.wall(s,W,D,0,E,opens,finish,sh)
  for z in [F0+i*ST for i in range(1,N)]+[E-.10]:tr.box(OAK,(0,Y,z),(W-.04,.13,.16))
  for x in(-W/2+.14,W/2-.14):tr.box(OAK,(x,Y,(.82+E)/2),(.18,.12,E-.82))
 for s in(-1,1):
  x=s*(W/2-.145)
  if s>0 and exposed:
   a=Mesh();t=Mesh();g=Mesh();holes=[]
   for i in range(N):
    for yy in(-D*.27,0,D*.28):
     z=F0+i*ST+1.52;w=1.27;hg=1.45;q=(yy-w/2,yy+w/2,z-hg/2,z+hg/2);holes.append(q)
     h.trim_window(t,g,yy,W/2-.04,z,w,hg,False);voids.append({'axis':'X','side':1,'box':q,'map_sign':-1,'kind':'end window'})
   h.wall(1,D-.62,W,0,E,holes,finish,a)
   for tar,src in((sh,a),(tr,t),(gl,g)):merge(tar,src,lambda p:(p[1],-p[0],p[2]))
  else:
   sh.box(ASH,(x,0,.40),(.29,D-.62,.8));sh.box(finish,(x,0,(.8+E)/2),(.29,D-.62,E-.8))
 # Catslide rear eave raised, actual wall closure under roof.
 if rk=='catslide':sh.box(finish,(0,-D/2+.155,E+.20),(W,.31,.40))
 top=roof(sh,ro,W,D,E,rise,rk,roofmat,finish)
 stairs=[]
 for i in range(N-1):
  x=(W/2-1.10)*(-1 if i%2==0 and not passage else 1);y=-D/2+.76
  q=(x-.64,x+.64,y-.12,y+18*.26+.18);stairs.append(q);h.staircase(fl,x,y,F0+i*ST,ST)
 for i in range(N):
  q=stairs[i-1]if i else None
  if i==0 and passage:q=(-W/2+.31,-W/2+.31+2.4,-D/2+.31,D/2-.31)
  h.box_floor(fl,W,D,F0+i*ST,q)
  if i>0:
   a0,a1,b0,b1=stairs[i-1];z=F0+i*ST
   for x in(a0,a1):
    fl.beam(OAK,(x,b0,z+.96),(x,b1,z+.96),.07,.06)
    for y in(b0,(b0+b1)/2,b1):fl.box(OAK,(x,y,z+.48),(.06,.06,.96))
 if passage:
  xp=-W/2+.31+2.4;sh.box(finish,(xp+.12,0,1.65),(.24,D-.62,3.3))
 obs=[m.obj(ID+'_'+k,(0,0,0),c)for m,k in[(sh,'Shell'),(tr,'Trim'),(gl,'Glass'),(ro,'Roof'),(fl,'FloorsStairs')]]+doors
 meta={'name':ID,'catalog_code':code,'status':'BLOCKOUT ONLY; room-capable structural envelope, no finished interior or interaction claim','footprint_m':[W,D],'ground_pivot_m':[0,0,0],'street_front_source':'+Y','floor_levels_m':[F0+ST*i for i in range(N)],'story_height_m':ST,'expected_roof_top_m':top,'party_wall_contract':'X− blind; X+ exposed end only'if exposed else'Both X blind','window_and_door_voids':voids,'stairs_reserve_m':stairs,'stairs_nominal_width_m':1.10 if N>1 else None,'stairs_nominal_rise_m':ST/18 if N>1 else None,'stairs_nominal_tread_m':.26 if N>1 else None,'entry_datum_m':.2,'door_clear_m':[1.10,2.24],'future_replacement':'same ground pivot/footprint/floor & entry/party side contract, no world scale','attic':'unoccupied and no access claim','roof_kind':rk}
 if passage:meta['clear_carriage_passage_m']=[2.40,2.60,D]
 return obs,meta
def main():
 assert len(list((ROOT.parent/'DenseRowKit'/'Maps').glob('*.png')))==18
 h.init();b.context.preferences.filepaths.save_version=0;allmeta={}
 for index,spec in enumerate(CAT):
  obs,meta=build(spec);folder=ROOT/meta['name'];folder.mkdir(exist_ok=True);records=[]
  for ob in obs:
   h.align_wood_uv(ob);b.ops.object.select_all(action='DESELECT');ob.select_set(True);b.context.view_layer.objects.active=ob
   pivot=ob.location.copy();ob.location=(0,0,0);b.context.view_layer.update();f=folder/(ob.name+'.fbx')
   b.ops.export_scene.fbx(filepath=str(f),use_selection=True,object_types={'MESH'},apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Y',axis_up='Z',bake_anim=False,path_mode='AUTO',add_leaf_bones=False,mesh_smooth_type='FACE')
   bb=[[float(fun(v.co[i]for v in ob.data.vertices))for i in range(3)]for fun in(min,max)]
   ob.location=pivot;records.append(dict(name=ob.name,file=f.name,pivot_source_m=list(pivot),bounds_local_m=bb,materials=[q.name for q in ob.data.materials],vertices=len(ob.data.vertices),polygons=len(ob.data.polygons)))
  meta['parts']=records;allmeta[meta['name']]=meta;(folder/'manifest.json').write_text(json.dumps(meta,indent=2))
  for ob in obs:ob.location.x+=(index%3-1)*14;ob.location.y+=(index//3)*17
 (ROOT/'manifest.json').write_text(json.dumps(allmeta,indent=2));b.ops.wm.save_as_mainfile(filepath=str(ROOT/'LowerPosadBlockoutCatalog_Candidate.blend'),compress=True)
 print('LOWER POSAD SIX BLOCKOUT SOURCE EXPORT DONE; NO RENDER / NO UE',flush=True)
if __name__=='__main__':main()

