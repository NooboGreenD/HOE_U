"""Ref-87 timber landing and ref-88 Synod clearing for W05."""
import math,sys,json
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_west_banks import graph,src,dest,eal
import dress_borpassazh_level as base
from math import sin,cos,pi
site=json.loads((src/'w05.json').read_text())
pal={}
for folder,slots in [
    ('Kit/Materials/MI_Kit_',dict(iron='BlackMetal',copper='Copper',teal='BrassPatina',cloth='RedCloth',vein='VeinGlow',obsidian='Coal')),
    ('Environment/West/Materials/MI_West_',dict(grey='GreyWood',pale='Lime',stone='WetStone')),
    ('Environment/Ashwood/Materials/MI_Dress_',dict(wood='Bark',dark='TarredTimber',cut='FreshWood',gold='WornBrass',light='WarmGlow'))]:
    for k,n in slots.items():pal[k]=u.load_asset('/Game/HOE/Art/'+folder+n)
assert all(pal.values())

def publish(name,m):
    path=dest+'/SM_W05_'+name
    dyn,slots=base.to_dynamic(m)
    if not eal.does_asset_exist(path):
        c=u.GeometryScriptCreateNewStaticMeshAssetOptions()
        c.enable_recompute_normals=False
        u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,path,c)
    asset=u.load_asset(path)
    opt=u.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True
    opt.new_materials=[pal[k] for k in slots]
    opt.new_material_slot_names=slots
    opt.enable_recompute_normals=False
    opt.emit_transaction=False
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,asset,opt,u.GeometryScriptMeshWriteLOD())
    asset.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert eal.save_loaded_asset(asset,False)
    print('WEST_SITE',name,dyn.get_triangle_count())

def post(m,x,y,h,base=-460,r=16):
    m.tube('dark',(x,y,base),(x,y,h),r*1.1,r,9,'cut')
    for dz in [17,38]:m.tube('iron',(x,y,h-dz-8),(x,y,h-dz),r+3,r+3,10)
def lantern(m,x,y,z):
    m.tube('gold',(x,y,z),(x,y,z+18),12,25,8)
    m.tube('light',(x,y,z+18),(x,y,z+58),20,22,8)
    m.tube('iron',(x,y,z+58),(x,y,z+81),32,6,8)
    for dx in [-16,16]:
        for dy in [-16,16]:m.tube('dark',(x+dx,y+dy,z+13),(x+dx,y+dy,z+62),2,2,4)

def timber(m,x,y,h,n,rows,length):
    for j in range(rows):
        for i in range(n-j):
            yy=y+(i-(n-j-1)/2)*41
            z=h+20+36*j
            dx=m.rng.uniform(-26,26)
            m.tube(m.rng.choice(['wood','dark','wood','grey']),(x-length/2+dx,yy,z),(x+length/2+dx,yy,z),21,19,9,'cut')
    for s in [-1,1]:
        a=x+length*.34*s
        m.box('dark',(a,y,h-4),(34,n*43+58,16))
        for v in [-1,1]:
            m.tube('iron',(a,y+v*n*22,h),(a,y+v*(n-rows+1)*20,h+rows*36+9),5,5,6)
        m.box('iron',(a,y,h+rows*36+9),(9,(n-rows+1)*42,9))

def deck(m,x,y,w,d,z):
    for j in range(int(w/32)):
        m.box(m.rng.choice(['grey','wood','grey','dark']),(x-w/2+j*32+16,y,z-7),(31,d+m.rng.uniform(-6,6),14))
    for sign in (-1,1):
        m.box('dark',(x,y+sign*(d/2-36),z-26),(w,29,30))
        for i in range(0,int(w/384)+1):
            post(m,x-w/2+26+i*373,y+sign*(d/2-36),z+44)
def quay():
    m=base.Mesh(87)
    for x,w in [(-7540,7552),(2440,3104),(8100,5696)]:
        deck(m,x,-1720,w,552,32)
        for t in [-.48,.48]:
            px=x+t*w
            post(m,px,-1490,335,0,12)
            lantern(m,px,-1490,335)
        for i in range(int(w/865)):
            px=x-w/2+420+i*865
            if -8800<px<-6800:continue
            timber(m,px,-2350,8,7,3+i%3,708)
    for i,x in enumerate([-11180,-9870,-6310,1610,7330,9400]):
        timber(m,x,-3140,10,9,5,995)
        timber(m,x,-2720,9,8,3,1115)
    return m

def rig(m,x,y,flip):
    post(m,x,y,1290,-370,44)
    for s in [-1,1]:
        m.tube('wood',(x+327*s,y-184,28),(x+14*s,y,724),26,18,8)
        m.tube('dark',(x+21*s,y-290,420),(x+21*s,y+914,942),22,18,8)
        m.tube('iron',(x+19*s,y,1240),(x+19*s,y+900,940),6,6,6)
    m.tube('gold',(x,y,1150),(x,y,1190),50,50,12)
    m.tube('iron',(x-66,y+882,949),(x+66,y+882,949),36,36,14)
    for s in [-1,1]:
        m.tube('iron',(x+16*s,y+882,951),(x+9*s,y+882,411),5,5,6)
        m.tube('dark',(x,y+882,412),(x+s*263,y+882,222),5,5,6)
    for j in range(3):m.tube('wood',(x-381,y+842+j*39,216),(x+381,y+842+j*39,216),20,20,10,'cut')
    m.tube('iron',(x-101,y,283),(x+101,y,283),55,55,14)
    m.tube('gold',(x-116,y,283),(x-93,y,283),89,89,16)
    m.box('cloth',(x+flip*105,y,1232),(210,6,83))
    lantern(m,x,y,1290)

def yard():
    m=base.Mesh(174)
    for x in [-8240,6170]:rig(m,x,-1815,1 if x<0 else -1)
    # Sorting shed with an open gable, braces and a timber rack.
    for x in [-14380,13200]:
        for s in (-1,1):
            for i in [-1,0,1]:
                post(m,x+i*841,-2670+s*403,560,-580,25)
                for j in (-1,1):
                    m.tube('grey',(x+i*841,-2670+s*403,334),(x+i*841+150*j,-2670+s*403,513),15,14,6)
            m.box('dark',(x,-2670+s*403,517),(1990,36,45))
            for i in range(13):
                m.box('dark' if i%3 else 'grey',(x-936+156*i,-2670+s*263,677),(158,618,25),90,-30*s)
        m.box('copper',(x,-2670,834),(2070,44,41))
        for i in [-1,1]:
            timber(m,x+i*413,-2670,21,11,7,724)
            lantern(m,x+i*802,-2240,416)
    return m

def boom():
    m=base.Mesh(870)
    water=dict(site['water'])
    def off(x):return water[min(water,key=lambda k:abs(k-x))]
    for i in range(8):
        x=-10800+i*985
        y=-427+101*sin(i*.69)
        z=off(x)
        timber(m,x,y,z-18,8,1,872)
        if i%3==0:timber(m,x-27,y,z+23,4,1,724)
    for s in [-1,1]:
        for i in range(9):
            x=-11300+i*989
            y=-421+101*sin((i-.5)*.69)+s*324
            z=off(x)
            post(m,x,y,z+132,z-508,15)
            if i:
                m.tube('wood',last,(x,y,z+11),18,18,9,'cut')
                m.tube('iron',(last[0],last[1],last[2]+26),(x,y,z+37),4,4,5)
            last=(x,y,z+11)
    return m

def root_fan():
    m=base.Mesh(88)
    for i,line in enumerate(site['veins']):
        for j,(a,b) in enumerate(zip(line,line[1:])):
            m.tube('obsidian',a[:3],b[:3],a[3]*1.12,b[3]*1.12,9)
            if j%5!=4 or i%3==0:
                m.tube('vein',(a[0],a[1],a[2]+a[3]*1.07),(b[0],b[1],b[2]+b[3]*1.07),a[3]*.086,b[3]*.086,5)
    return m

def shrine():
    m=base.Mesh(880)
    x,y,z=3510,0,site['shrine_z']
    m.box('stone',(x,y,z-241),(906,928,482))
    m.box('pale',(x,y,z+9),(940,963,33))
    for i in range(7):
        a=x-447-42*i
        m.box('stone',(a,y,z-72-i*16),(53,420,163))
    for i in range(16):
        a=i*pi/8
        m.tube('dark',(x+407*cos(a),y+407*sin(a),z),(x+407*cos(a),y+407*sin(a),z+567),20,14,8)
        if i not in (7,8,9):
            m.box('pale',(x+400*cos(a),y+400*sin(a),z+208),(25,161,388),math.degrees(a))
            m.box('light',(x+396*cos(a),y+396*sin(a),z+462),(14,113,113),math.degrees(a))
    for lo,hi,r,t,key in [(513,551,487,503,'gold'),(551,873,546,95,'teal'),(872,942,95,71,'copper'),(942,1008,45,24,'gold')]:
        m.tube(key,(x,y,z+lo),(x,y,z+hi),r,t,16)
    # Eight-spoke Synod seal and a broken ring of prayer fires.
    for i in range(24):
        a,b=i*pi/12,(i+1)*pi/12
        q=(x,y+204*cos(a),z+1195+204*sin(a))
        m.tube('gold',q,(x,y+204*cos(b),z+1195+204*sin(b)),12,12,8)
        if i%3==0:m.tube('gold',(x,y,z+1195),q,12,8,7)
    for a,b,h,i in site['ring']:
        m.tube('stone',(a,b,h-63),(a,b,h+34),99,72,8)
        m.tube('iron',(a,b,h+31),(a,b,h+254),36,22,8)
        m.tube('gold',(a,b,h+246),(a,b,h+282),35,69,9)
        m.tube('light',(a,b,h+283),(a,b,h+359),48,5,7)
    return m

if __name__=='__main__':
    graph('W05_Sites',json.loads((src/'w05_plants.json').read_text()))
    for name,f in [('LogWharf',quay),('Rigging',yard),('LogBoom',boom),('VeinFan',root_fan),('WatchShrine',shrine)]:
        if not eal.does_asset_exist(dest+'/SM_W05_'+name):publish(name,f())
    print('WEST_SITES_BUILT')
