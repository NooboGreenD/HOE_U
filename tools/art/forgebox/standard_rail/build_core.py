"""Independent standard-gauge rail kit geometry/material helpers. All lengths metres, X forward, Z up.
UV0 is repeat tiling in metres (not unique lightmap). UV1 automatically box projected on request later.
Original HOE assets are read-only references; this file builds new geometry only.
"""
import bpy, math, json, os, random, struct, zlib
import numpy as np
from mathutils import Vector
from math import sin, cos, pi
from pathlib import Path
BASE=Path(__file__).resolve().parent
TEX=BASE/'Textures'
MATS={}
PALETTE={
# id: sRGB tint, metallic, roughness, wear amount, height
'BlackIron': ((.19,.20,.205),.87,.42,.55,.008),
'Steel': ((.46,.48,.48),.98,.29,.28,.002),
'IronOxide': ((.34,.235,.17),.82,.58,.7,.009),
'CopperPaint': ((.48,.24,.14),.68,.46,.9,.008),
'Brass': ((.67,.43,.20),.97,.31,.48,.003),
'Wood': ((.37,.235,.145),0,.57,.6,.012),
'WoodDark': ((.225,.145,.091),0,.56,.45,.008),
'GreenEnamel': ((.16,.30,.245),.15,.46,.25,.003),
'MaroonEnamel': ((.34,.145,.12),.2,.45,.28,.003),
'MailOchre': ((.38,.26,.125),.15,.48,.28,.003),
'Canvas': ((.72,.59,.41),0,.82,.22,.006),
'Leather': ((.23,.12,.075),0,.47,.3,.004),
'Coal': ((.036,.032,.029),.025,.91,.72,.006),
'StoneOre': ((.25,.21,.17),.10,.88,.55,.009),
'Glass': ((.34,.53,.55),.0,.13,.06,0),
'Lamp': ((1,.77,.34),0,.23,0,0),
'RedLamp': ((.56,.075,.035),0,.25,0,0),
'GaugePaper': ((.76,.66,.48),0,.85,.1,.002),
'VeinIndicator': ((.055,.43,.35),0,.21,.08,0)
}

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.unit_settings.system='METRIC'; s.unit_settings.scale_length=1
    s.render.engine='BLENDER_EEVEE'
    s.render.resolution_x=1440; s.render.resolution_y=900; s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    try: s.render.image_settings.color_mode='RGB'
    except: pass
    s.view_settings.view_transform='AgX'
    s.world=bpy.data.worlds.new('Studio World')
    s.world.use_nodes=True; s.world.node_tree.nodes['Background'].inputs[0].default_value=(.24,.28,.32,1); s.world.node_tree.nodes['Background'].inputs[1].default_value=.35
    MATS.clear()

def _noise(x,y,rng,fx,fy):
    # Isotropic periodic random field, many independent directions.
    n=x.shape[0]; q=np.fft.fftfreq(n)*n
    fy_,fx_=np.meshgrid(q,q,indexing='ij')
    rad=(fx_/max(fx,1))**2+(fy_/max(fy,1))**2
    flt=np.exp(-rad*.5)
    flt[0,0]=0
    white=rng.normal(0,1,(n,n))
    v=np.fft.ifft2(np.fft.fft2(white)*flt).real
    return np.clip(v/max(v.std(),1e-8),-2.8,2.8)*.55

def _png_rgb(path,array):
    # Direct PNG bytes: no render color management for data maps.
    a=np.clip(np.round(array*255),0,255).astype(np.uint8)
    n,m,_=a.shape
    def chunk(tag,data):
        typ=tag+data
        return struct.pack('>I',len(data))+typ+struct.pack('>I',zlib.crc32(typ)&0xffffffff)
    rows=b''.join(bytes([0])+a[i,:,:].tobytes() for i in range(n-1,-1,-1))
    path.write_bytes(bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>2I5B',m,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows,6))+chunk(b'IEND',b''))

def texture(name,tag,array,colorspace):
    TEX.mkdir(exist_ok=True)
    path=TEX/f'T_{name}_{tag}.png'; n=array.shape[0]
    if not path.exists(): _png_rgb(path,array)
    im=bpy.data.images.load(str(path),check_existing=True)
    im.colorspace_settings.name=colorspace
    return im

def material(name):
    if name in MATS: return MATS[name]
    c,metal,rough,wear,h=PALETTE[name]
    m=bpy.data.materials.new(name); m.diffuse_color=(*c,1); m.use_nodes=True
    nd=m.node_tree.nodes; lk=m.node_tree.links; bs=nd.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*c,1); bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough
    if name=='Coal': bs.inputs['Specular IOR Level'].default_value=.10
    if name=='Glass':
        bs.inputs['Transmission Weight'].default_value=.12
        bs.inputs['Alpha'].default_value=.42
        try: m.surface_render_method='DITHERED'
        except: pass
    elif name in ['Lamp','RedLamp','VeinIndicator']:
        bs.inputs['Emission Color'].default_value=(*c,1); bs.inputs['Emission Strength'].default_value=2.2 if name=='Lamp' else .5
    else:
        n=512; rng=np.random.default_rng(sum(ord(ch) for ch in name)*479)
        y,x=np.meshgrid(np.linspace(0,1,n,endpoint=False),np.linspace(0,1,n,endpoint=False),indexing='ij')
        coarse=_noise(x,y,rng,4,4); fine=_noise(x,y,rng,45,47)
        fleck=rng.normal(0,.1,(n,n))
        if name.startswith('Wood'):
            grain=_noise(x,y,rng,3,115)
            pattern=.22*coarse+.07*fine+.095*grain+.045*fleck
        elif name in ('Canvas','Leather'):
            pattern=.1*fine+.05*fine*fleck+.05*coarse
        else:
            pattern=.19*coarse+.085*fine+.06*fleck
        variation=pattern*wear
        col=np.clip(np.array(c,dtype=np.float32)[None,None,:]*(1+variation[:,:,None]),0,1)
        if name in ('CopperPaint','BlackIron','IronOxide'):
            rust=np.maximum((coarse+.4*fine)-.23,0)*.34*wear
            col=col*(1-rust[:,:,None])+np.array([.48,.22,.09])[None,None,:]*rust[:,:,None]
        rv=np.clip(rough+.10*coarse*wear+.08*fine*wear+.055*fleck,.06,.95)
        height=(coarse*.018+fine*.012+fleck*.008)*h
        dx=(np.roll(height,-1,1)-np.roll(height,1,1))*n/2; dy=(np.roll(height,-1,0)-np.roll(height,1,0))*n/2
        normal=np.stack([-dx,-dy,np.ones_like(dx)],axis=-1); normal/=np.linalg.norm(normal,axis=2,keepdims=True)
        for tag,arr,space,input_name in [('BaseColor',col,'sRGB','Base Color'),('Roughness',np.repeat(rv[:,:,None],3,axis=2),'Non-Color','Roughness'),('Normal',(normal*.5+.5),'Non-Color','Normal')]:
            im=texture(name,tag,arr,space)
            imn=nd.new('ShaderNodeTexImage'); imn.image=im; imn.label=tag; imn.extension='REPEAT'
            if tag=='Normal':
                nm=nd.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=.28
                lk.new(imn.outputs['Color'],nm.inputs['Color']); lk.new(nm.outputs['Normal'],bs.inputs['Normal'])
            else: lk.new(imn.outputs['Color'],bs.inputs[input_name])
    MATS[name]=m; return m

class Mesh:
    def __init__(self):
        self.v=[]; self.f=[]; self.m=[]; self.s=[]
    def add(self,vs,fs,mat,smooth=False):
        k=len(self.v); self.v.extend([tuple(v) for v in vs]); self.f.extend([tuple(k+i for i in f) for f in fs]); self.m.extend([mat]*len(fs))
        self.s.extend(smooth if isinstance(smooth,list) else [smooth]*len(fs))
    def box(self,mat,center,dim):
        x,y,z=center; a,b,c=[e/2 for e in dim]
        vs=[(x+i*a,y+j*b,z+k*c) for i,j,k in [(-1,-1,-1),(-1,1,-1),(1,1,-1),(1,-1,-1),(-1,-1,1),(-1,1,1),(1,1,1),(1,-1,1)]]
        self.add(vs,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],mat)
    def plate(self,mat,c,dim,bevel=.025,axis='z'):
        # chamfered plate; 8-sided plan, flat faces
        nx,ny,nz=c; a,b,t=[v/2 for v in dim]
        bvl=min(bevel,a*.8,b*.8)
        xy=[(-a+bvl,-b),(a-bvl,-b),(a,-b+bvl),(a,b-bvl),(a-bvl,b),(-a+bvl,b),(-a,b-bvl),(-a,-b+bvl)]
        v=[(nx+x,ny+y,nz+k*t) for k in (-1,1) for x,y in xy]
        self.add(v,[tuple(reversed(range(8))),tuple(range(8,16))]+[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)],mat)
    def tube(self,mat,start,end,r0,r1=None,n=20,cap=True):
        a=Vector(start); b=Vector(end); v=b-a
        if v.length<1e-8:return
        d=v.normalized(); q=Vector((0,0,1)) if abs(d.z)<.88 else Vector((1,0,0)); u=d.cross(q).normalized(); w=d.cross(u)
        r1=r0 if r1 is None else r1
        verts=[p+r*(u*cos(2*pi*i/n)+w*sin(2*pi*i/n)) for p,r in ((a,r0),(b,r1)) for i in range(n)]
        faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]; sm=[True]*n
        if cap:faces+=[tuple(reversed(range(n))),tuple(range(n,2*n))]; sm +=[False,False]
        self.add(verts,faces,mat,sm)
    def path(self,mat,coords,r,n=10):
        for a,b in zip(coords,coords[1:]): self.tube(mat,a,b,r,n=n)
    def lathe(self,mat,center,profile,axis='z',n=32):
        # closed profile boundary (axial offset, radius), revolved. Profile including r=0 is supported via cap elsewhere.
        x,y,z=center
        def p(a,r,i):
            q=2*pi*i/n; u,v=r*cos(q),r*sin(q)
            if axis=='x':return x+a,y+u,z+v
            if axis=='y':return x+v,y+a,z+u
            return x+u,y+v,z+a
        verts=[p(a,r,i) for a,r in profile for i in range(n)]
        faces=[]
        for k in range(len(profile)):
            nxt=(k+1)%len(profile)
            for i in range(n): j=(i+1)%n; faces.append((k*n+i,k*n+j,nxt*n+j,nxt*n+i))
        self.add(verts,faces,mat,True)
    def ring(self,mat,a,b,radius,tube=.016,axis='x',n=36):
        self.lathe(mat,a,[(b-tube,radius),(b-tube*.7,radius+tube*.7),(b,radius+tube),(b+tube*.7,radius+tube*.7),(b+tube,radius),(b+tube*.7,radius-tube*.7),(b,radius-tube),(b-tube*.7,radius-tube*.7)],axis,n)
    def beam(self,mat,a,b,width,height=None):
        a=Vector(a); b=Vector(b); d=(b-a).normalized()
        q=Vector((0,1,0)) if abs(d.y)<.8 else Vector((0,0,1))
        u=d.cross(q).normalized()*width/2; v=d.cross(u).normalized()*(height or width)/2
        vs=[p+i*u+j*v for p in (a,b) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        self.add(vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    def rivet(self,mat,c,normal=(0,1,0),radius=.025,height=.014,n=10):
        p=Vector(c); d=Vector(normal).normalized()
        self.tube(mat,p-d*.004,p+d*height,radius,radius*.76,n)
    def roof(self,mat,x0,x1,halfwidth,zspring,rise,thick=.05,n=28):
        verts=[]
        for x in (x0,x1):
            for dz in (0,-thick):
                for i in range(n+1):
                    a=i*pi/n; verts.append((x,halfwidth*cos(a),zspring+rise*sin(a)+dz))
        a=n+1; faces=[]
        for k in (0,1):
            for i in range(n):
                u=k*a+i; f=(u,u+1,u+1+2*a,u+2*a); faces.append(f if k==0 else f[::-1])
        for x in (0,1):
            for i in range(n):
                u=x*2*a+i; faces.append((u,u+a,u+a+1,u+1) if x==0 else (u,u+1,u+a+1,u+a))
        for i in (0,n):
            faces.append((i,i+2*a,i+3*a,i+a))
        self.add(verts,faces,mat,[True]*(2*n)+[False]*(2*n+2))
    def obj(self,name,pivot=(0,0,0),collection=None):
        vx,vy,vz=pivot
        me=bpy.data.meshes.new(name); me.from_pydata([(x-vx,y-vy,z-vz) for x,y,z in self.v],[],self.f); me.update()
        ob=bpy.data.objects.new(name,me); (collection or bpy.context.scene.collection).objects.link(ob); ob.location=pivot
        names=list(dict.fromkeys(self.m))
        for m in names: me.materials.append(material(m))
        ids={m:i for i,m in enumerate(names)}
        uv=me.uv_layers.new(name='UV0_Tile')
        for p,m,s in zip(me.polygons,self.m,self.s):
            p.material_index=ids[m]; p.use_smooth=s
            axis=max(range(3),key=lambda j:abs(p.normal[j]))
            ij=[i for i in range(3) if i!=axis]
            for li in p.loop_indices:
                a=self.v[me.loops[li].vertex_index]
                uv.data[li].uv=(a[ij[0]],a[ij[1]])
        # Recalculate coherent polygon normals on our disconnected but closed primitives.
        import bmesh
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()
        return ob

def col(name):
    c=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c

def wheelset(name,x,z,r,collection,spokes=12,crank=0,axle_end=.80):
    m=Mesh(); cy=.7525; tread=.128; flange_center=.6755; flange_thick=.030; flange_r=r+.031
    for s in (-1,1):
        y=s*cy
        # ring steel tread (rail top exactly z=0), inner flange extends down 31mm; inner face clears rail gauge.
        m.lathe('Steel',(x,y,z),[(-.064,r-.076),(-.064,r-.01),(-.046,r),(.046,r),(.064,r-.01),(.064,r-.076)],'y',56)
        m.lathe('Steel',(x,s*flange_center,z),[(-flange_thick/2,r-.045),(-flange_thick/2,r+.015),(0,flange_r),(flange_thick/2,r+.015),(flange_thick/2,r-.045)],'y',56)
        m.lathe('BlackIron',(x,y,z),[(-.047,r-.15),(-.047,r-.075),(.047,r-.075),(.047,r-.15)],'y',48)
        hubr=max(.105,r*.19)
        m.tube('IronOxide',(x,y-.087,z),(x,y+.087,z),hubr,n=24)
        m.tube('Steel',(x,y-s*.132,z),(x,y+s*.145,z),hubr*.61,n=24)
        if spokes:
            for i in range(spokes):
                a=2*pi*i/spokes
                a2=a+.055
                m.beam('BlackIron',(x+hubr*cos(a2),y,z+hubr*sin(a2)),(x+(r-.12)*cos(a),y,z+(r-.12)*sin(a)),.044 if r<.6 else .065,.069 if r<.6 else .10)
        else:
            m.tube('BlackIron',(x,y-.044,z),(x,y+.044,z),r-.09,n=40)
        # grease cap and hub fasteners
        for i in range(6):
            a=2*pi*i/6
            m.rivet('Steel',(x+hubr*.75*cos(a),y+s*.103,z+hubr*.75*sin(a)),(0,s,0),.018,.013,8)
        if crank:
            # 90-degree quartering; local +X left, +Z right (same across all drivers)
            px,pz=(x+crank,z) if s<0 else (x,z+crank)
            m.tube('BlackIron',(px,y+s*.025,pz),(px,y+s*.20,pz),.135,.12,20)
            m.tube('Steel',(px,y+s*.20,pz),(px,y+s*.26,pz),.076,.074,20)
            m.tube('Brass',(px,y+s*.25,pz),(px,y+s*.28,pz),.094,.088,18)
            # offset balance mass opposite crank
            a=pi if s<0 else 1.5*pi
            for i in range(5):
                q=a+(i-2)*.15
                m.tube('BlackIron',(x+(r-.22)*cos(q),y-.055,z+(r-.22)*sin(q)),(x+(r-.22)*cos(q),y+.055,z+(r-.22)*sin(q)),.10,.10,12)
    m.tube('Steel',(x,-axle_end,z),(x,axle_end,z),max(.064,r*.115),n=20)
    return m.obj(name,(x,0,z),collection)

def bounds(obj):
    pts=[obj.matrix_world@Vector(v) for v in obj.bound_box]
    return [[round(min(p[i] for p in pts),5) for i in range(3)],[round(max(p[i] for p in pts),5) for i in range(3)]]

def export_modules(asset,objs,manifest,stage='01'):
    dest=BASE/asset; dest.mkdir(exist_ok=True); exp=dest/'FBX'; exp.mkdir(exist_ok=True)
    bpy.context.view_layer.update()
    # all object pivots recorded in rail-top coordinates. FBX modules each at origin to preserve local pivot.
    entries=[]
    for ob in objs:
        p=ob.location.copy(); bb=bounds(ob); ob['RailDatum']='X forward, Z = rail top in metres'; ob['PivotMetres']=list(p)
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active=ob
        ob.location=(0,0,0); bpy.context.view_layer.update()
        path=exp/(ob.name+'.fbx')
        bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,global_scale=1.0,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='X',axis_up='Z',object_types={'MESH'},bake_anim=False,path_mode='RELATIVE',embed_textures=False,mesh_smooth_type='FACE',add_leaf_bones=False, use_mesh_modifiers=True)
        ob.location=p; bpy.context.view_layer.update()
        entries.append({'name':ob.name,'file':str(path.relative_to(BASE)).replace('\\','/'),'pivot_m':[round(v,5) for v in p],'bounds_world_m':bb,'vertices':len(ob.data.vertices),'polygons':len(ob.data.polygons),'material_slots':[m.name for m in ob.data.materials]})
    manifest.update({'asset':asset,'units':'metres','axis':'X forward, Y left/right, Z up','rail_top_z_m':0,'gauge_inner_m':1.435,'railhead_tread_y_m':[-.7525,.7525],'flange_center_y_m':[-.6755,.6755],'flange_outer_gap_m':1.381,'coupler_z_m':1.0,'fbx_axis_forward':'X','fbx_axis_up':'Z','parts':entries,'UV0':'repeat tiling in metres, not unique bake/lightmap','PBR':{m:{'base_srgb':c,'metallic':me,'roughness':r} for m,(c,me,r,_,_) in PALETTE.items() if m in MATS}})
    (dest/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    return dest

def stage_scene(length,width=3,rail=True):
    s=bpy.context.scene; st=col('99 Studio - exclude export')
    m=Mesh()
    if rail:
        # exact inner edges +/-717.5mm with 70mm top, Z=0
        for side in (-1,1):
            y=side*.7525
            m.box('Steel',(0,y,-.035),(length+4,.07,.07)); m.box('IronOxide',(0,y,-.105),(length+4,.036,.105)); m.box('Steel',(0,y,-.166),(length+4,.135,.04))
        for i in range(int((length+4)/.62)+1):
            x=-(length+4)/2+i*.62
            m.box('WoodDark',(x,0,-.248),(.22,2.50,.12))
            for y in (-.7525,.7525):
                m.box('BlackIron',(x,y,-.184),(.17,.18,.025))
                for dy in (-.086,.086):m.rivet('Steel',(x,y+dy,-.17),(0,0,1),.023,.014,7)
    m.obj('STUDIO_TRACK_DATUM',collection=st)
    floor=Mesh(); floor.box('BlackIron',(0,0,-.40),(length+14,11,.16)); f=floor.obj('STUDIO_FLOOR',collection=st)
    # neutral smooth floor tint instead of iron
    mat=bpy.data.materials.new('NeutralStudioFloor'); mat.diffuse_color=(.21,.23,.25,1); mat.use_nodes=True; bs=mat.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(.21,.23,.25,1); bs.inputs['Roughness'].default_value=.84
    f.data.materials.clear(); f.data.materials.append(mat)
    def area(name,power,loc,size,color):
        ld=bpy.data.lights.new(name,'AREA'); ld.energy=power; ld.color=color; ld.shape='DISK'; ld.size=size
        ob=bpy.data.objects.new(name,ld); st.objects.link(ob); ob.location=loc; ob.rotation_euler=(Vector((0,0,1.8))-ob.location).to_track_quat('-Z','Y').to_euler()
    area('Warm key',4200,(length*.12,-9,10),10,(1,.82,.63))
    area('Cool fill',2800,(-length*.30,7,7),10,(.63,.80,1))
    area('Rim',4500,(length*.35,4,9),9,(1,.92,.78))
    cam=bpy.data.cameras.new('Studio Camera'); ob=bpy.data.objects.new('Studio Camera',cam); st.objects.link(ob); s.camera=ob
    cam.type='ORTHO'; return ob

def setcam(cam,pos,target,scale):
    cam.location=pos; cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.ortho_scale=scale

def render_views(dest,cam,length,views,centerz=1.9):
    s=bpy.context.scene
    for view in views:
        if view=='three':
            setcam(cam,(length*.72,-length*.85,7.2),(0,0,centerz),length*1.25)
            s.render.resolution_x=1440;s.render.resolution_y=900
        elif view=='side':
            setcam(cam,(0,-length*1.5,centerz),(0,0,centerz),length*1.10)
            s.render.resolution_x=1600;s.render.resolution_y=620
        elif view=='front':
            setcam(cam,(length*1.5,0,centerz),(0,0,centerz),6.1)
            s.render.resolution_x=780;s.render.resolution_y=900
        elif view=='rear':
            setcam(cam,(-length*1.5,0,centerz),(0,0,centerz),6.1)
            s.render.resolution_x=780;s.render.resolution_y=900
        elif view=='interior':
            setcam(cam,(length*.22,-length*.50,10),(0,0,1.9),length*1.14)
            s.render.resolution_x=1500;s.render.resolution_y=900
        elif view=='top':
            setcam(cam,(0,0,25),(0,0,0),length*1.10)
            s.render.resolution_x=1600;s.render.resolution_y=620
        elif view=='cab':
            setcam(cam,(-8.7,-3.3,4.0),(-6.0,0,2.6),5.5)
            s.render.resolution_x=1100;s.render.resolution_y=820
        elif view=='detail':
            setcam(cam,(1,-5,2.7),(0,0,1),5.5)
            s.render.resolution_x=1120;s.render.resolution_y=820
        else:continue
        s.render.filepath=str(dest/(view+'.png')); bpy.ops.render.render(write_still=True)

def save_scene(dest,name):
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/(name+'.blend')),compress=True)

