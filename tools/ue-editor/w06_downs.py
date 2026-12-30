"""Broken heaths, forest transitions and sheltered folds of W06."""
from w06_moor import *
def run(tag):
    if tag.startswith('way'):
        import w06_way
        yield from importlib.reload(w06_way).run(tag[3:])
        return
    if tag=='tint':yield from tint()
    if tag=='atlas':yield from atlas()
    if tag=='ribs':yield from ribs()
    if tag=='plant':yield from plant()
    if tag=='look':yield from outlook()
    if tag in ('check','earth'):
        import raise_w06_downs
        importlib.reload(raise_w06_downs).elevate(tag=='earth')
    if tag=='reserve':
        import w06_wild
        cuts=load('downs_ranges')
        assert len(cuts)==30 and all(-1360000<x<-360000 and 446000<y<1030000 and 0<r<75000 and hypot(x+496877,y-995104)-r>=135000 for x,y,r in cuts)
        yield from w06_wild.mask_region('Footings','Hollows','Hollows',cuts)
        print('DOWNS_RESERVE',len(cuts),dirty())
    if tag=='survey':yield from survey()
    if tag=='flora':yield from flora()
    yield
def survey():
    before=dirty()
    p,r=test_et20.ws.get_level_viewport_camera_info()
    print('DOWNS_VIEW',xyz(p),r.pitch,r.yaw,before)
    camera=[xyz(p),[r.pitch,r.yaw,r.roll]]
    keys={'Nature_West','W06_Ridges','W06_PCG_NorthBraes'}
    cur=current(keys)
    out={}
    for k,a in cur.items():
        if not k.startswith(('W06_', 'Nature_West')):continue
        center,ext=a.get_actor_bounds(False)
        c=a.get_component_by_class(u.StaticMeshComponent)
        out[k]=[pos(a),xyz(center),xyz(ext),c.static_mesh.get_name()if c and c.static_mesh else a.get_class().get_name()]
        if k in keys:print('DOWNS_OBJ',k,out[k][:3])
        if k=='W06_Ridges':print('DOWNS_SKIN',[(str(i),m.get_name()if m else '-')for i,m in zip(c.get_material_slot_names(),c.get_materials())])
    dump('downs_objects',out)
    dump('downs_view',camera)
    print('DOWNS_SAVED',len(out),dirty()-before)
    yield

def flora():
    names={k for k in load('downs_objects') if k.startswith('W06_PCG_') and k not in ('W06_PCG_Embankment','W06_PCG_RootHeather','W06_PCG_Courtyards','W06_PCG_StationHeather','W06_PCG_StoneFlowers','W06_PCG_WindowBeds','W06_PCG_Bends')}
    cur=current(names|{'Nature_West'})
    record={}
    for k in sorted(names):
        a=cur[k];rows=[]
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            sm=c.static_mesh
            if not sm:continue
            box=sm.get_bounding_box()
            rr=hypot(max(abs(box.min.x),abs(box.max.x)),max(abs(box.min.y),abs(box.max.y)))
            for i in range(c.get_instance_count()):
                t=c.get_instance_transform(i,True)
                if isinstance(t,tuple):t=t[1]
                v=t.translation
                if -1360000<v.x<-340000 and 420000<v.y<1060000:
                    rows.append([round(v.x),round(v.y),round(v.z),round(rr*abs(t.scale3d.x))])
                if i%6200==6199:yield
        if rows:record[k]=rows
        print('DOWNS_INST',k,len(rows));yield
    dump('downs_pcgs',record)
    c=cur['Nature_West'].get_editor_property('pcg_component')
    print('DOWNS_NATURE',c.get_graph().get_name(),sum(map(len,record.values())))
    for n in c.get_graph().get_editor_property('nodes'):
        s=n.get_settings()
        if isinstance(s,u.HoePlantingSettings):
            print('DOWNS_RULE',n.get_editor_property('node_title'),s.get_editor_property('biomes'),s.get_editor_property('map').get_name())
    yield from frames('',[bird('PlainsWas',[-780000,829000,-2800],[-716160,1060537,80025],90),bird('TollWas',[-1006000,579500,2200],[-936000,637000,24400],84),bird('HeartWas',[-839000,815000,-2700],[-783000,945000,34100],85)])


def ribs():
    k=library();before=dirty()
    parts=load('downs_bands')
    manifest=[]
    for name,rows in parts.items():
        pivot=[round(sum(p[i]for p in rows)/len(rows))for i in range(3)]
        m=Mesh(61231+int(name));q=m.rng
        for a,b,h,s,t in rows:
            x,y,z=[(p-v)/100 for p,v in zip((a,b,h),pivot)]
            yaw=degrees(atan2(t,s))+90+q.uniform(-22,22)
            size=q.uniform(.68,1.52)
            for j in range(q.randint(4,8)):
                # Canted exposed beds. A buried lower lip prevents gaps on the downslope side.
                ex,ey=turn(((j-2.27)*2.1*size,q.uniform(-1.85,1.72)),yaw)
                ox,oy=x+ex,y+ey;oz=z+ex*s+ey*t
                w=q.uniform(1.48,3.8)*size;d=q.uniform(1.17,2.84)*size
                ht=(2.91/(1+abs(j-2.16)*.51)+q.uniform(-.45,.84))*size
                n=q.choice([6,7,9]);axis=radians(yaw+q.uniform(-16,17))
                rim=[]
                for l in range(n):
                    phi=(l+q.uniform(-.174,.174))*2*pi/n
                    f=q.uniform(.73,1.22);u0,v=w*cos(phi)*f,d*sin(phi)*f
                    rim.append((u0*cos(axis)-v*sin(axis),u0*sin(axis)+v*cos(axis)))
                shift=q.uniform(-.21,.237)
                last=None
                for r,(e,u0) in enumerate([(-2.39,1.25),(.44,1),(.72,.975),(.79,1.086),(1,.739)]):
                    ring=[]
                    for U,V in rim:
                        Z=(s*U+t*V)*(.53 if e>0 else 1.24)+q.uniform(-.08,.08)*size+shift*.16*V
                        ring.append((ox+U*u0+shift*e,oy+V*u0,oz+(ht*e if e>0 else e)+Z))
                    if last:
                        mat='PortLichen' if r==3 else 'BeddedCape'
                        for l in range(n):
                            for tri in [(last[l-1],last[l],ring[l]),(last[l-1],ring[l],ring[l-1])]:
                                k.facet(m,mat,tri,(ox,oy,oz+ht*e*.82),q.uniform(.44,.9))
                    last=ring
                for l in range(n):
                    k.facet(m,'BeddedCape',[(ox,oy,oz+ht+.22),ring[l-1],ring[l]],(ox,oy,oz-.32),q.uniform(.55,.89))
            for j in range(4):
                U,V=turn((q.uniform(-8,8),q.uniform(.84,6.11)),yaw)
                k.chip(m,'BeddedCape',(x+U,y+V,z+s*U+t*V-.08),(q.uniform(.48,2.43),q.uniform(.45,1.54),q.uniform(.39,1.43)),yaw+q.uniform(-32,32),.52,tilt=q.uniform(-.27,.31))
        key='FellStone'+name
        forge(key,m);yield
        manifest.append((key,key,pivot,0,True))
    yield from make(manifest,before,'fellstone')
    print('DOWNS_ROCKS',len(manifest),sum(map(len,parts.values())),dirty()-before)
def outlook():
    yield from frames('',[bird('PlainsNow',[-780000,829000,-2800],[-716160,1060537,80025],90),bird('TollNow',[-1006000,579500,2200],[-936000,637000,24400],84),bird('HeartNow',[-839000,815000,-2700],[-783000,945000,34100],85)])


def plant():
    before=dirty();seeds=load('downs_seed')
    assert (src/'downs_saved.json').is_file()
    crowns={'DownOak':(2650,'#Oak_A #Oak_A #Oak_B #Oak_C'),'FellPine':(2400,'@Pine @Pine @Pinelet'),'Spore':(2240,'Nurse Chalice Nurse Clasp')}
    ground={'Thorn':(501,'Briar0 Briar1 @Briar'),'Shale':(693,'Slate0 Slate1 Felt @Gravel'),'Heath':(530,'Ling2 Ling3 @Heather Ling2'),'Brake':(278,'Brake Brake @Sedge Ling0'),'Ling':(244,'Ling1 Ling0 @Wildflower @Heather')}
    bands=load('downs_bands')
    rr=dict(DownOak=13.56,FellPine=4.64,Spore=16.7,Thorn=3.12,Shale=2.27,Heath=3.58,Brake=2.86,Ling=1.53)
    from collections import Counter,defaultdict
    blocks=defaultdict(list)
    for row in bands.values():
        for x,y,*_ in row:
            for i in range(-1,2):
                for j in range(-1,2):blocks[x//4800+i,y//4800+j].append((x,y))
    ctr=Counter();hide=[]
    for group,spec,shadow in [('Canopy',crowns,set(crowns)),('Fells',ground,{'Thorn'})]:
        valid={}
        for kind in spec:
            raw=seeds[kind];rows=[]
            for j,row in enumerate(raw):
                if j%425==424:yield
                x,y,z,t,s=row
                r=rr[kind]*s
                if any(hypot(a-x,b-y)<(1760+r*100)for a,b in blocks[x//4800,y//4800]):
                    ctr['scree']+=1;continue
                hit=u.SystemLibrary.line_trace_single(world,u.Vector(x,y,z+3300),u.Vector(x,y,z-460),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
                if isinstance(hit,tuple):hit=hit[1]
                if not hit:ctr['absent']+=1;continue
                info=hit.to_tuple()
                c=next((v for v in info if isinstance(v,u.PrimitiveComponent)),None)
                if not c:ctr['none']+=1;continue
                a=c.get_owner()
                if not isinstance(a,u.LandscapeProxy):
                    ctr[a.get_actor_label()]+=1;continue
                if abs(info[4].z-z)>58:ctr['height']+=1;continue
                # Set roots on the true collision surface, with a slight foot embed.
                row[2]=round(info[4].z-s*(9 if kind in crowns else 4.2),2)
                rows.append(row+[j])
            valid[kind]=rows
            print('DOWNS_GROW',kind,len(rows),len(raw))
        dump('downs_safe_'+group,valid)
        print('DOWNS_OMIT',ctr.most_common(5))
        assert all(len(v)>18 for v in valid.values())
        yield from scatter('Wild'+group,'downs_groups_'+group,valid,spec,before,shadow)
    print('DOWNS_PLANTED',dirty()-before)
    yield from outlook()


def ecology(texture='T_W06_Facies'):
    path=dest+'/'+texture
    if eal.does_asset_exist(path):tex=u.load_asset(path)
    else:
        task=u.AssetImportTask()
        setprops(task,filename=str(src/(texture+'.tga')),destination_path=dest,automated=True,replace_existing=False,save=False)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex=u.load_asset(path)
    assert tex
    setprops(tex,srgb=False,compression_settings=u.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP,
        address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,
        never_stream=True,mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    assert eal.save_loaded_asset(tex,False)
    print('DOWNS_TEX',tex.get_name(),tex.get_editor_property('compression_settings'))
    return tex

def expr(m,code,kind,label,x,y,**kwargs):
    import dress_borpassazh_level as base
    node=base._expr(m,u.MaterialExpressionCustom,x,y,code=code,output_type=kind,description=label)
    pins=[]
    for name in kwargs:
        pin=u.CustomInput();pin.set_editor_property('input_name',name);pins.append(pin)
    node.set_editor_property('inputs',pins)
    for name,n in kwargs.items():
        if isinstance(n,tuple):assert u.MaterialEditingLibrary.connect_material_expressions(n[0],n[1],node,name)
        else:base._link(n,node,name)
    return node
def atlas(runoff=False):
    import dress_borpassazh_level as base
    tex=ecology('T_W06_Runoff' if runoff else 'T_W06_Facies')
    yield
    old=base.MAT_DIR
    try:
        base.MAT_DIR=dest;m=base._new_material('M_W06_WaterMeadow' if runoff else 'M_W06_BrokenHeath')
    finally:base.MAT_DIR=old
    setprops(m,blend_mode=u.BlendMode.BLEND_TRANSLUCENT,material_domain=u.MaterialDomain.MD_DEFERRED_DECAL)
    E=base._expr;ty=u.CustomMaterialOutputType
    p=E(m,u.MaterialExpressionWorldPosition,-1554,-310)
    bounds='return (Pos.xy-float2(-664000.,710400.)+400.)/float2(333600.,184800.);' if runoff else 'return (Pos.xy-float2(-1376000.,425600.)+400.)/float2(1056000.,646400.);'
    uv=expr(m,bounds,ty.CMOT_FLOAT2,'W06 bounds',-1311,164,Pos=p)
    mask=E(m,u.MaterialExpressionTextureSample,-1018,179,texture=tex,sampler_type=base._sampler(tex))
    base._link(uv,mask,'UVs')
    t=u.load_asset('/Game/HOE/World/West/Ashwood/T_W05_Scree')
    assert t
    srcnode=E(m,u.MaterialExpressionTextureObject,-997,-329,texture=t,sampler_type=base._sampler(t))
    albedo="""
    float2 w=Pos.xy*.01;
    float2 t=mul(float2x2(.801,-.599,.599,.801),w);
    float2 bend=Texture2DSample(Grit,GritSampler,t/163.).rg-.48;
    float b=Texture2DSample(Grit,GritSampler,w/44.+.74*bend).r;
    float c=Texture2DSample(Grit,GritSampler,t/9.81+.38*bend).g;
    float d=Texture2DSample(Grit,GritSampler,w/1.53+.071*bend).r;
    float fleck=Texture2DSample(Grit,GritSampler,t/.423).b;
    float vigor=Site+.155*bend.x+.147*bend.y+.135*(b-.45)+.134*(c-.53);
    float sod=smoothstep(.22,.58,vigor);
    float flowering=smoothstep(.50,.73,vigor+.36*(c-.49)+.39*(d-.48));
    float grey=smoothstep(.71,.91,vigor+bend.x*.22);
    float3 peat=float3(.038,.040,.026);
    float3 greens=float3(.093,.102,.040);
    float3 straw=float3(.173,.127,.054);
    float3 weeds=lerp(greens,straw,smoothstep(.32,.68,b+.14*bend.y));
    float3 baseTone=lerp(peat,weeds,sod);
    baseTone=lerp(baseTone,float3(.135,.057,.091),flowering*.85);
    baseTone=lerp(baseTone,float3(.156,.152,.117),grey*.78);
    float light=saturate(.31*b+.29*c+.272*d+.128*fleck);
    return baseTone*(.41+1.54*smoothstep(.19,.85,light));
    """
    opacity="""
    float heightCM=(Bounds.g*256.+Bounds.b)*(25800./257.)-6200.;
    float difference=abs(Pos.z-heightCM);
    return saturate(Bounds.r)*(.945-.945*smoothstep(23.,108.,difference));
    """
    color=expr(m,albedo,ty.CMOT_FLOAT3,'Peat, seed heads, rust and ling',-499,-380,Pos=p,Grit=srcnode,Site=(mask,'A'))
    alpha=expr(m,opacity,ty.CMOT_FLOAT1,'Paint only at terrain height',-465,233,Pos=p,Bounds=mask)
    for n,key in [(color,u.MaterialProperty.MP_BASE_COLOR),(alpha,u.MaterialProperty.MP_OPACITY)]:
        assert u.MaterialEditingLibrary.connect_material_property(n,'',key)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    print('DOWNS_ATLAS',m.get_name(),dirty())
    yield

def tint():
    key='W06_HeatherWeather';before=dirty()
    material=u.load_asset(dest+'/M_W06_BrokenHeath')
    assert material
    a=current({key}).get(key)
    if a is None:
        a=spawn(u.DecalActor,key,[-848000,748800,5380])
    assert a.get_package().get_path_name()not in before
    a.modify();c=a.get_component_by_class(u.DecalComponent);c.modify()
    a.set_actor_rotation(u.Rotator(pitch=-90),False)
    c.set_editor_property('decal_size',u.Vector(13800,323200,528000))
    c.set_editor_property('fade_screen_size',0.)
    c.set_decal_material(material)
    commit([a],before)
    print('DOWNS_GLAZE',a.get_actor_bounds(False),dirty()-before)
    yield from outlook()

