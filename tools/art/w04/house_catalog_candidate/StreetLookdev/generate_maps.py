"""Original seeded stone textures, CPU only, PBR output, periodic repeat."""
from PIL import Image,ImageDraw,ImageFilter,ImageChops,ImageEnhance
from pathlib import Path
import math,random,json,hashlib
ROOT=Path(__file__).parent
MAPS=ROOT/'Maps';MAPS.mkdir(exist_ok=True)
N=1024
def clamp(x): return max(0,min(255,round(x)))
def torus_noise(seed,grid):
 r=random.Random(seed); a=Image.new('L',(grid+1,grid+1))
 rows=[[r.randrange(256) for _ in range(grid)]for _ in range(grid)]
 a.putdata([rows[y%grid][x%grid] for y in range(grid+1) for x in range(grid+1)])
 return a.resize((N+N//grid,N+N//grid),Image.Resampling.BICUBIC).crop((N//grid//2,N//grid//2,N+N//grid//2,N+N//grid//2))
def make_stone(name,cols,rows,scale,seed,colors,grout,rough,joint,wet,irregular=1):
 r=random.Random(seed); cw=N/cols;ch=N/rows
 c=Image.new('RGB',(N,N),grout);h=Image.new('L',(N,N),30)
 mask=Image.new('L',(N,N));q=Image.new('L',(N,N),230);d=ImageDraw.Draw(c);dh=ImageDraw.Draw(h);dm=ImageDraw.Draw(mask);dq=ImageDraw.Draw(q)
 for j in range(rows):
  shift=(j%2)*.5*cw+r.uniform(-.12,.12)*cw
  # Each shared boundary jitter independent but periodic; stone outlines never overlap.
  jitter=[r.uniform(-.17,.17)*cw for i in range(cols)]
  for i in range(cols):
   x0=i*cw+shift+jitter[i]+joint/2;x1=(i+1)*cw+shift+jitter[(i+1)%cols]-joint/2
   y0=j*ch+joint/2+r.uniform(-.04,.04)*ch;y1=(j+1)*ch-joint/2+r.uniform(-.04,.04)*ch
   rad=r.uniform(.09,.19)*min(x1-x0,y1-y0);k=irregular*r.uniform(1,3)
   pts=[(x0+rad,y0+r.uniform(-k,k)),((x0+x1)/2,y0+r.uniform(-k,k)),(x1-rad,y0+r.uniform(-k,k)),(x1,y0+rad),(x1+r.uniform(-k,k),(y0+y1)/2),(x1,y1-rad),(x1-rad,y1),(x0+rad,y1+r.uniform(-k,k)),(x0,y1-rad),(x0+r.uniform(-k,k),(y0+y1)/2),(x0,y0+rad)]
   tint=r.choice(colors);v=r.uniform(.85,1.14);tint=tuple(clamp(a*v+r.uniform(-3,3))for a in tint)
   top=r.randrange(157,219);rr=clamp(rough+r.uniform(-20,18)-wet*r.uniform(0,30))
   for tx in (-N,0,N):
    for ty in (-N,0,N):
     pp=[(x+tx,y+ty)for x,y in pts]
     d.polygon(pp,fill=tint);dh.polygon(pp,fill=top);dm.polygon(pp,fill=255);dq.polygon(pp,fill=rr)
 # blur wrap with padded 9-tile image, for seamless sculpted edges
 def wrap_blur(im,rad):
  a=Image.new(im.mode,(3*N,3*N))
  for x in range(3):
   for y in range(3):a.paste(im,(x*N,y*N))
  return a.filter(ImageFilter.GaussianBlur(rad)).crop((N,N,2*N,2*N))
 h=wrap_blur(h,max(1.3,joint*.35)); m=wrap_blur(mask,2)
 coarse=torus_noise(seed+1,9);mid=torus_noise(seed+2,43);fine=torus_noise(seed+3,180)
 cp=c.load(); hp=h.load();mp=m.load();qp=q.load();a=coarse.load();b=mid.load();f=fine.load()
 normal=Image.new('RGB',(N,N));np=normal.load();orm=Image.new('RGB',(N,N));op=orm.load()
 heights=Image.new('L',(N,N));vp=heights.load()
 # Real stone mottles, fine granite grain; no painted specular highlights.
 for y in range(N):
  for x in range(N):
   stone=mp[x,y]/255;co=(a[x,y]-128)/128;md=(b[x,y]-128)/128;fn=(f[x,y]-128)/128
   factor=1+(.15*co+.12*md+.075*fn)
   rr,gg,bb=cp[x,y];mineral=stone*(2.5*md+1.5*fn)
   darkness=1-stone*wet*max(0,co)*.15
   cp[x,y]=(clamp(rr*factor*darkness+mineral),clamp(gg*factor*darkness),clamp(bb*factor*darkness-mineral*.45))
   vp[x,y]=clamp(hp[x,y]+stone*(10*md+5*fn))
   op[x,y]=(clamp(110+145*stone),clamp(qp[x,y]+10*md+8*fn-wet*30*max(0,co)),0)
 for y in range(N):
  ym=(y-1)%N;yp=(y+1)%N
  for x in range(N):
   dx=(vp[(x+1)%N,y]-vp[(x-1)%N,y])*.027;dy=(vp[x,yp]-vp[x,ym])*.027
   length=math.sqrt(dx*dx+dy*dy+1)
   # DirectX green down: convention matches established Forgebox normal import.
   np[x,y]=(clamp(127.5-127.5*dx/length),clamp(127.5+127.5*dy/length),clamp(127.5+127.5/length))
 for tag,im in [('BaseColor',c),('NormalDX',normal),('ORM',orm)]:im.save(MAPS/(name+'_'+tag+'.png'),optimize=True)
 return {'world_tile_cm':[scale,scale,scale],'approx_block_cm':[scale/cols,scale/rows],'pixel_size':N,'normal':'DirectX green down','ORM':'R AO; G roughness; B metallic=0','density':cols*rows,'base_colors_srgb':colors}
data={}
data['RoadCobble']=make_stone('RoadCobble',9,16,240,8238,[(88,85,80),(96,91,82),(75,76,76),(111,103,91),(87,87,83),(70,74,78)],(53,50,45),112,5,1.0,1.4)
data['SidewalkPaver']=make_stone('SidewalkPaver',6,9,270,1124,[(132,127,116),(122,121,118),(110,108,102),(141,135,123),(124,117,107)],(75,72,65),180,4,.25,.8)
data['FoundationStone']=make_stone('FoundationStone',8,12,240,5173,[(139,126,108),(117,114,106),(131,126,117),(118,111,97),(148,139,123)],(98,89,76),196,4,.1,1.0)
# Lighter lime/wood candidate uses original project images, copied into isolated output with tonal changes;
# no source alterations. Keep original UV for these as texel density already authored.
src=ROOT.parent/'DenseRowKit'/'Maps'
for name,source,bright,contrast in [('WarmPlaster','LimePlaster',1.22,1.04),('WeatheredOak','WeatheredOak',1.22,1.13)]:
 for kind in ('BaseColor','Normal','Roughness'):
  im=Image.open(src/(source+'_'+kind+'.png')).convert('RGB')
  if kind=='BaseColor':im=ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(bright)).enhance(contrast)
  if kind=='Normal':
   # Convert OpenGL +Y to DirectX exactly once.
   red,green,blue=im.split();im=Image.merge('RGB',(red,ImageChops.invert(green),blue));tag='NormalDX'
  else:tag=kind
  im.save(MAPS/(name+'_'+tag+'.png'))
 data[name]={'uv_scale':[.72,.72] if name=='WarmPlaster' else [1,1],'pixel_size':im.width,'normal':'DirectX green down','source':source}
sheet=Image.new('RGB',(1024,768),(36,37,39));dr=ImageDraw.Draw(sheet)
for i,n in enumerate(data):
 x=(i%3)*340;y=(i//3)*380
 dr.text((x+10,y+5),n,fill='white')
 for k,tag in enumerate(('BaseColor','NormalDX','ORM' if i<3 else 'Roughness')):
  im=Image.open(MAPS/(n+'_'+tag+'.png'));im.thumbnail((330,108)) if False else None
  if k==0:sheet.paste(im.resize((320,250)),(x+10,y+23))
  else:sheet.paste(im.resize((155,96)),(x+10+(k-1)*165,y+280))
sheet.save(ROOT/'MapEvidence.png')
data['files_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(MAPS.glob('*.png'))}
(ROOT/'manifest.json').write_text(json.dumps(data,indent=2))
print('PASS',len(data['files_sha256']),'original/candidate maps')
