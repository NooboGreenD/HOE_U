"""Build the eastern surface from the 15 ref-04 masks. Requires Pillow, numpy, scipy."""
import json, zlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.interpolate import CubicSpline

ROOT = Path(__file__).resolve().parents[2]
src = ROOT/'docs/assets/maps/provinces'
out = ROOT/'HOE/Saved/EastSurface'
out.mkdir(exist_ok=True)
cm = 2.5924/4*100000/24
step = 2
size = (2650,2400)
ids = np.zeros(size, 'u1')
for rec in json.loads((src/'provinces.json').read_text())['provinces']:
    if not rec['id'].startswith('E'):
        continue
    x,y = rec['offset_px']
    tile = np.asarray(Image.open(src/(rec['id']+'.png')))[:,:,3]>127
    h,w = tile.shape
    part = ids[y-460:y-460+h,x-3270:x-3270+w]
    assert not part[tile].any()
    part[tile] = int(rec['id'][1:])
assert set(np.unique(ids))==set(range(16))
# Grid in atlas pixels, annotations expressed in a 720 x 795 view of the cropped atlas.
Y,X = np.indices((1326,1201), dtype=np.float32)
x,y = X*.6,Y*.6
wx,wy = (X*step+3270-1811)*cm,(Y*step+460-2218)*cm
owner = ids[1::2,1::2]
land = np.pad(owner,((0,1),(0,1)))
dist = nd.distance_transform_edt(ids>0)-nd.distance_transform_edt(ids==0)
shore = nd.map_coordinates(dist,[Y*2-.5,X*2-.5],order=1)
rng = np.random.default_rng(216)
def noise(n):
    return nd.map_coordinates(rng.normal(size=(int(1326/n)+5,int(1201/n)+5)).astype('f'),[Y/n+2,X/n+2],order=3)
def field(v,s=10):
    return nd.gaussian_filter(np.asarray([0]+v,'f')[land],s)/np.maximum(.05,nd.gaussian_filter((land>0).astype('f'),s))
def line(points):
    im=Image.new('L',(1201,1326),255)
    ImageDraw.Draw(im).line([(round(a/.6),round(b/.6)) for a,b in points],fill=0)
    return nd.distance_transform_edt(np.asarray(im))*.6
def bell(d,r):
    return np.exp(-(d/r)**2)
large,mid,fine,rock = [noise(i) for i in [51,17,5,1.8]]
base=field([245,120,105,19,87,108,58,98,25,74,179,73,137,102,280])
rough=field([97,43,42,6,56,35,13,39,9,21,51,13,56,32,115])
z=base+rough*(.6*large+.36*mid+.15*fine+.053*rock)
for pts,width,peak in [
 ([(280,68),(301,75),(328,59),(357,60),(366,74)],16,1510),
 ([(339,64),(325,88),(315,108),(312,129)],10,1090),
 ([(254,39),(261,87),(277,133),(316,171)],13,820),
 ([(539,101),(577,123),(588,156)],12,470),
 ([(616,165),(599,197),(567,218)],7,315),
 ([(340,307),(362,332),(379,367)],10,205),
 ([(272,681),(322,676),(375,686),(427,672),(450,650)],15,1340),
 ([(272,699),(281,730),(293,764)],13,790),
 ([(176,483),(241,483),(333,516)],22,73)]:
    d=line(pts)
    z+=peak*bell(d+mid*1.35,width)*np.clip(.85+.13*mid+.07*fine+.035*rock,.38,1.25)
# Ochre escarpments, red terraces and the fracture through E13.
rift=line([(390,400),(423,432),(451,458),(472,480),(496,490),(532,542),(548,576)])
z+=bell(rift-7,5)*(240+55*fine)-bell(rift,2.4)*167
mesa=bell(line([(456,369),(498,377),(555,368),(589,403),(625,422)]),23)
z+=np.round(mesa*(3.3+mid*.28))*55
z+=field([0]*13+[1,0])*np.maximum(0,mid+.32*fine)*53
z=np.maximum(z,4+abs(fine))
# Splines use shared bends at confluences. Distort the centreline, never
# the sampled distance field, so narrow tributaries remain connected.
water=np.full_like(z,999.)
def stream(points,width):
    p=np.asarray(points,float)
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    t=np.linspace(0,s[-1],int(s[-1]*8)+2)
    curve=CubicSpline(s,p,bc_type='natural')
    xy=curve(t)
    norm=curve(t,1)[:,::-1]*[1,-1]
    norm/=np.maximum(.01,np.linalg.norm(norm,axis=1,keepdims=True))
    phase=rng.uniform(0,6.28,3)
    bend=1.55*np.sin(.29*t+phase[0])+.62*np.sin(.63*t+phase[1])+.24*np.sin(1.7*t+phase[2])
    fade=np.minimum(1,np.min(abs(t[:,None]-s),axis=1)/6)
    xy+=norm*(bend*fade)[:,None]
    q=np.round(xy/.6).astype(int)
    lo=np.maximum([0,0],q.min(0)-70)
    hi=np.minimum([1201,1326],q.max(0)+71)
    sl=np.s_[lo[1]:hi[1],lo[0]:hi[0]]
    im=Image.new('L',tuple(hi-lo),255)
    ImageDraw.Draw(im).line(list(map(tuple,q-lo)),fill=0)
    d=nd.distance_transform_edt(np.asarray(im))*.6
    thickness=np.clip(width*(.86+.15*mid[sl]+.1*fine[sl]),.54,width*1.37)
    water[sl]=np.minimum(water[sl],d-thickness)

for pts,width in [
 ([(316,110),(298,145),(286,172),(263,202),(280,230),(292,246),(288,282),(300,306),(278,316),(247,314),(232,300),(208,311),(206,329),(215,347),(215,364),(188,383),(176,367),(146,351),(144,368),(117,378),(89,406),(71,406),(32,437)],1.64),
 ([(178,268),(194,289),(213,295),(232,300)],.66),
 ([(161,311),(191,320),(206,329)],.75),
 ([(223,249),(225,269),(232,300)],.69),
 ([(282,315),(293,317),(305,315),(302,324),(294,344)],.88),
 ([(294,344),(285,358),(279,384),(284,395),(303,398),(310,411),(322,416),(324,436),(340,450),(372,482),(409,473),(443,495),(473,542),(502,578),(521,630),(516,656)],1.04),
 ([(373,482),(350,491),(323,496),(299,484)],.66),
 ([(469,130),(431,164),(412,194),(414,214),(398,241),(421,270),(470,290),(491,280),(505,291),(522,321),(497,343),(510,374),(538,381),(568,379),(594,403),(633,409)],1.35),
 ([(515,170),(520,205),(499,234),(477,265),(491,280)],.95),
 ([(388,297),(438,309),(470,290)],.73),
 ([(474,326),(484,315),(495,313),(505,291)],.86),
 ([(572,255),(590,291),(634,296),(667,311)],1.04),
 ([(435,358),(465,377),(493,387),(510,374)],1.1),
 ([(381,404),(410,428),(440,436),(462,464),(482,477),(526,497),(563,470),(587,443)],1.17),
 ([(526,497),(528,527),(542,554),(526,581),(502,578)],.96),
 ([(416,514),(457,552),(473,542)],.81),
 ([(118,471),(128,519),(103,583),(49,618)],.78)]:
    stream(pts,width)

def lake(a,b,rx,ry,angle):
    c,s=np.cos(angle),np.sin(angle)
    u=(x-a)*c+(y-b)*s
    v=(y-b)*c-(x-a)*s
    return (np.hypot(u/rx,(v-.009*u*u)/ry)-1)*ry+.36*fine+.5*mid

oko=lake(294,344,16,8.35,.67)
water=np.minimum(water,oko)
for spec in [(305,315,6.3,4.2,-.92),(279,311,4.2,2.1,-.38),(502,277,4,2.1,-.4),(459,180,9,4,-.17)]:
    water=np.minimum(water,lake(*spec))
# Channels drain to the global sea. Smooth the valley slopes before cutting the bed.
z=z*(1-np.exp(-(np.maximum(water,0)/6.7)**1.35))+np.clip(water*5,-17,2)
z=np.minimum(z, np.maximum(-25,shore*24))
z=np.where(shore>0,z*(1-np.exp(-np.maximum(shore,0)/7)),np.maximum(-25,shore*3))
# Retain the detailed E09 port as the surface within its apron.
px,py=wx-4200000,wy+1604000
r=np.hypot(px/38700,py/48200)+.018*np.sin(py/1700)+.022*np.cos(px/2900)
port=np.frombuffer(zlib.decompress((ROOT/'tools/world/e09_port_heights.f32.zlib').read_bytes()),'<f4').reshape(321,321)
h=(nd.map_coordinates(port,[(py+66000)/400,(px+60000)/400],order=1,mode='nearest')+4500)/100
blend=np.clip((r-1)/.55,0,1)
z=np.where(r<1.55,(1-blend)*(h-1.6)+blend*z,z)
z=np.where(r<1,np.minimum(z,h-2),z)
z=np.where(r<.91,-15,z)
# Channel follows the two existing ferry approaches in cm, including the
# northerly return leg. Keep the port floor beneath the separate quay mesh.
inlet_x=[-400000,-310000,-230000,-180000,-130000,-96000,-62000,-41000,-21000,0]
inlet_y=[-190000,-111000,-60000,-36500,-20500,-9800,-3500,-900,500,0]
inlet_w=[75000,68000,61500,43700,38800,33500,27300,21000,19800,16000]
offset=abs(py-np.interp(px,inlet_x,inlet_y))
margin=(offset-np.interp(px,inlet_x,inlet_w))*.001
bed=np.clip(margin+1.6*rock+2.7*fine,-14,48)
z=np.where((px<0)&(r>.97),np.minimum(z,bed),z)
# A plateau under Valt, then individual rock shelves for the 16 shrines.
places=[]
def shelf(name,cx,cy,rad,height,angle):
    ix,iy=round(cx/.6),round(cy/.6)
    ir=int(rad*2/.6)+3
    sl=np.s_[iy-ir:iy+ir+1,ix-ir:ix+ir+1]
    d=np.hypot(x[sl]-cx,y[sl]-cy)
    t=np.clip((d-rad)/(rad*.55),0,1)
    z[sl]=height+(z[sl]-height)*t*t*(3-2*t)
    places.append(dict(name=name,x=round((cx/.3+1459)*cm),y=round((cy/.3-1758)*cm),
                       z=round(height*100-4500),yaw=round(angle,3)))
    return int(land[iy,ix])

assert shelf('E10_Valt',246.6,375,12.5,73,-32)==10
for i in range(16):
    a=(i+.5)*np.pi/8
    dx=16*np.cos(a)*np.cos(.67)-8.35*np.sin(a)*np.sin(.67)
    dy=16*np.cos(a)*np.sin(.67)+8.35*np.sin(a)*np.cos(.67)
    candidates=[]
    for da in np.linspace(-.26,.26,35):
        ux,uy=dx*np.cos(da)-dy*np.sin(da),dx*np.sin(da)+dy*np.cos(da)
        for sc in np.arange(.91,1.86,.015):
            cx,cy=294+ux*sc,344+uy*sc
            ix,iy=round(cx/.6),round(cy/.6)
            if land[iy,ix]==6 and 1.75<water[iy,ix]<4.8 and oko[iy,ix]<6:
                if all(np.hypot((cx/.3+1459)*cm-q['x'],(cy/.3-1758)*cm-q['y'])>28000 for q in places):
                    candidates.append((abs(water[iy,ix]-2.15)+abs(da)*5+.6*abs(oko[iy,ix]-2.15),cx,cy))
    assert candidates, i
    _,cx,cy=min(candidates)
    shelf('E06_Oko_%02d'%(i+1),cx,cy,1.22,7,np.degrees(np.arctan2(344-cy,294-cx)))
(out/'places.json').write_text(json.dumps(places,indent=2))
# Province palettes blend across administrative boundaries.
palette=np.array([[68,99,81],[142,149,91],[134,116,99],[89,113,91],[97,128,95],
 [112,139,92],[191,165,90],[107,149,106],[81,121,104],[128,146,101],[174,98,64],
 [159,157,86],[113,132,105],[192,140,75],[101,99,104]])
color=np.stack([field(list(c),7) for c in palette.T],-1)
def mix(c,weight):
    global color
    color=color+(np.array(c)-color)*np.clip(weight,0,1)[:,:,None]
gy,gx=np.gradient(z,step*cm/100)
slope=np.hypot(gy,gx)
mix([84,78,74],(slope-.25)*1.8)
mix([212,192,137],(6-z)/6)
mix([216,228,231],(z-870+fine*54)/245)
mix([63,62,68],bell(rift,2.4))
mix([71,107,74],bell(water-1.6,1.6)*.52)
# Cultivated patches separated by hedges in the grain basin.
farm=field([0]*6+[1]+[0]*8,9)*np.clip((water-1.7)/3,0,1)
u1=(x*.89+y*.45+mid*.46)/4.7
v1=(y*.89-x*.45+fine*.15)/3.2
fields=np.mod(np.sin(np.floor(u1)*77+np.floor(v1)*39)*43758.5453,2)-1
mix([117,137,68],farm*(fields+.7)*.53)
mix([224,188,104],farm*(.7-fields)*.47)
mix([77,94,58],farm*((u1%1<.09)|(v1%1<.09))*.6)
mix([90,83,60],np.clip(1.52-r,0,1)*(px>0))
mix([82,108,76],bell(shore-6,5)*.24)
woods=field([.89,.23,.46,.39,.86,.48,.15,.46,.36,.53,.18,.1,.4,.12,.52],8)
woods*=np.clip(.62+.52*mid+.32*fine+.21*rock,0,1)*np.clip(1.7-slope*4,0,1)
woods*=np.clip((750-z)/190,0,1)*np.clip((z-3)/10,0,1)
mix([43,80,54],woods*.65)
color*=np.clip(1-.17*gx-.21*gy,.73,1.19)[:,:,None]
color*=np.clip(.97+.065*large+.055*mid+.035*fine+.03*rock,.62,1.22)[:,:,None]
color=np.clip(color/255,0,1)**2.2
normal=np.stack([-gx,-gy,np.ones_like(z)],-1)
normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
zz=z*100-4500
# A shared lattice, with a submerged skirt assigned to the nearest province.
nearest=nd.distance_transform_edt(owner==0,return_distances=False,return_indices=True)
cells=owner[tuple(nearest)]
cells[np.maximum.reduce([shore[:-1,:-1],shore[1:,:-1],shore[:-1,1:],shore[1:,1:]]) < -3]=0
manifest=[]
for k in range(1,16):
    j,i=np.where(cells==k)
    a=j*1201+i
    ids1,idx=np.unique(np.stack([a,a+1201,a+1202,a+1],1),return_inverse=True)
    idx=idx.reshape(-1,4)
    tris=idx[:,[0,1,2,2,3,0]].reshape(-1,3)
    v,u=np.divmod(ids1,1201)
    ox,oy=round(wx[v,u].mean()/100)*100,round(wy[v,u].mean()/100)*100
    buf=np.column_stack([wx[v,u]-ox,wy[v,u]-oy,zz[v,u],normal[v,u],color[v,u]])
    assert np.isfinite(buf).all() and len(tris)
    name=f'E{k:02d}'
    (out/(name+'.bin')).write_bytes(buf.astype('<f4').tobytes()+tris.astype('<i4').tobytes())
    manifest.append(dict(code=name,x=ox,y=oy,vertices=len(buf),triangles=len(tris),peak_m=round(z[v,u].max())))
(out/'surface.json').write_text(json.dumps(manifest,indent=2))
print(sum(q['triangles'] for q in manifest),[q['peak_m'] for q in manifest])

