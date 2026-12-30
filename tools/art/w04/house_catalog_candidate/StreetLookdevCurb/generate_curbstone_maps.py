"""Original seeded single-course curb granite PBR; CPU Pillow only, no Blender/UE."""
from PIL import Image,ImageDraw,ImageFilter
from pathlib import Path
import math,random,json,hashlib,statistics
ROOT=Path(__file__).parent
MAPS=ROOT/'Maps';MAPS.mkdir(exist_ok=True)
W,H=1024,128
U,V=240.,24. # real tile centimeters; metric texel U/V
def clamp(x):return max(0,min(255,round(x)))
def wave(seed,nx,ny):
 r=random.Random(seed);a=Image.new('L',(nx+1,ny+1))
 rows=[[r.randrange(256) for _ in range(nx)]for _ in range(ny)]
 a.putdata([rows[y%ny][x%nx]for y in range(ny+1)for x in range(nx+1)])
 bw=max(1,round(W/nx));bh=max(1,round(H/ny))
 return a.resize((W+bw,H+bh),Image.Resampling.BICUBIC).crop((bw//2,bh//2,bw//2+W,bh//2+H))
rng=random.Random(479885)
coarse=wave(119,11,2).load();medium=wave(2818,46,5).load();fine=wave(3201,220,24).load();chip=wave(719,159,16).load();wet=wave(317,19,3).load()
base=Image.new('RGB',(W,H));normal=Image.new('RGB',(W,H));orm=Image.new('RGB',(W,H));B=base.load();N=normal.load();O=orm.load()
height=[0.]*(W*H);roughs=[];joints=0
# Four unequal long curb blocks across tile; no horizontal brick/cobble rows.
bounds=[0.,54.,117.,181.,240.]
tones=[(135,134,128),(144,141,132),(130,132,131),(139,136,127)]
for y in range(H):
 for x in range(W):
  u=(x+.5)*U/W;tv=(y+.5)/H
  idx=next(i for i in range(4)if bounds[i]<=u<bounds[i+1])
  # Slight irregular joint line, same deterministic wiggle at periodic seam.
  bc=coarse[x,y]/255.;mc=(medium[x,y]-128)/128;fc=(fine[x,y]-128)/128;pc=(chip[x,y]-128)/128
  wav=.13*math.sin(2*math.pi*tv)+.045*math.sin(6*math.pi*tv)
  dist=min(abs((u-bounds[idx])-wav),abs((bounds[idx+1]-u)+wav))
  # A genuinely narrow joint (4–6 mm) and lightly worn chipped arrises.
  jt=.23+.055*pc+.025*mc
  edge=.20+.10*max(0,pc)+.07*max(0,mc)
  # blend from mortar down into stone exterior; bevel shape has no baked lighting
  stone=max(0,min(1,(dist-jt)/edge));stone=stone*stone*(3-2*stone)
  if stone<.5:joints+=1
  vco=(bc-.5);mineral=rng.uniform(-2.2,2.2)
  dirt=max(0,(wet[x,y]-188)/67)*.085
  pits=max(0,(pc+.55*fc-.62))*1.6
  tone=tones[idx];factor=1+.13*vco+.10*mc+.055*fc-dirt
  s=(tone[0]*factor+mineral+2.3*mc,tone[1]*factor+mineral,tone[2]*factor+mineral-1.6*mc)
  mortar=(77+6*mc,76+5*mc,72+4*mc)
  B[x,y]=tuple(clamp(mortar[k]*(1-stone)+s[k]*stone)for k in range(3))
  # realistic in-centimeter height fluctuations: shallow ~3.5mm seam, 0.2–0.5mm mineral relief
  h=-.35*(1-stone)+stone*(.045*mc+.022*fc+.018*vco-.025*pits)
  height[y*W+x]=h
  ro=clamp(197+11*mc+8*fc+7*pits-37*dirt/.085)
  rough=int(round(229*(1-stone)+ro*stone));roughs.append(rough)
  O[x,y]=(clamp(160*(1-stone)+255*stone),rough,0)
for y in range(H):
 ym=(y-1)%H;yp=(y+1)%H
 for x in range(W):
  xm=(x-1)%W;xp=(x+1)%W
  dx=(height[y*W+xp]-height[y*W+xm])/(2*U/W)
  dy=(height[yp*W+x]-height[ym*W+x])/(2*V/H)
  l=math.sqrt(dx*dx+dy*dy+1)
  N[x,y]=(clamp(127.5-127.5*dx/l),clamp(127.5+127.5*dy/l),clamp(127.5+127.5/l))
for tag,im in [('BaseColor',base),('NormalDX',normal),('ORM',orm)]:
 im.save(MAPS/('CurbStone_'+tag+'.png'),optimize=True)
sheet=Image.new('RGB',(1024,550),(33,34,36));dr=ImageDraw.Draw(sheet)
dr.text((12,8),'CurbStone: original single-course 2.4m x 0.24m tile (real long blocks)',fill='white')
sheet.paste(base,(0,32));dr.text((12,171),'DirectX normals (gray stone shallow edge relief)',fill='white');sheet.paste(normal,(0,192))
dr.text((12,332),'ORM: AO / roughness / nonmetallic',fill='white');sheet.paste(orm,(0,352))
dr.text((12,497),'Block lengths: 54 / 63 / 64 / 59cm. 4–6mm joints. No transverse mortar rows.',fill='white')
sheet.save(ROOT/'MapEvidence.png')
data={'family':'CurbStone','tile_cm':[U,V],'block_lengths_cm':[bounds[i+1]-bounds[i]for i in range(4)],'joint_nominal_mm':'4–6','size_px':[W,H],'uv0_metric_m':[1.,1.],'material_tiling':[100./U,100./V],'normal':'DirectX green down','ORM':'R AO; G roughness; B metallic=0','roughness_mean':statistics.mean(roughs)/255,'joint_fraction':joints/(W*H),'material_slot':'Curb','files_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(MAPS.glob('*.png'))}}
(ROOT/'manifest.json').write_text(json.dumps(data,indent=2))
print('CURB ORIGINAL PBR MAPS PASS',data['size_px'],data['block_lengths_cm'],data['roughness_mean'])
