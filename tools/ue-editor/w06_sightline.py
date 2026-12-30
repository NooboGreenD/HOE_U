"""Local sight line for W06 forest PCG. No global camera or profile overrides."""
from w06_ecotone import *
from collections import Counter,defaultdict
def run(tag):
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    if tag=='survey':yield from inventory()
    if tag=='owners':yield from owners()
    if tag=='points':yield from points()
    if tag=='build':yield from build()
    if tag=='check':
        m=u.load_asset(bark_path);mel=u.MaterialEditingLibrary
        gate=mel.get_material_property_input_node(m,u.MaterialProperty.MP_OPACITY_MASK)
        inputs=mel.get_inputs_for_material_expression(m,gate)
        print('LENS_INPUT',[i.get_class().get_name()for i in inputs])
        assert len(inputs)==2
        mel.recompile_material(m)
        if m.get_package().get_path_name() in dirty():assert eal.save_loaded_asset(m,False)
        for i in range(24):yield
        print('LENS_STATS',str(mel.get_statistics(m))[:250],dirty())
        yield from play('B')
    if tag=='bind':yield from bind()
    if tag.startswith('play'):yield from play(tag[4:])
    yield

def inventory():
    out={};i=0
    for a in actors.get_all_level_actors():
        label=a.get_actor_label()
        if not label.startswith('W06_PCG_'):continue
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            sm=c.static_mesh
            if not sm or not c.get_instance_count():continue
            key=sm.get_name()
            bounds=sm.get_bounding_box()
            if bounds.max.z<255:continue
            if key not in out:
                info=out[key]=dict(name=sm.get_path_name().split('.')[0],actors={},materials=[m.get_name() if m else None for m in c.get_materials()],z=round(bounds.max.z))
                info['refs']=list(map(str,eal.find_package_referencers_for_asset(info['name'],False)))
            out[key]['actors'][label]=c.get_instance_count()
            i+=1
            if i%10==0:yield
    dump('lens_inventory',out)
    print('LENS_INVENTORY',len(out),i,dirty())
    print('LENS_BITS',[(p,hasattr(u,p))for p in ['MaterialExpressionShadowPassSwitch','MaterialExpressionPixelDepth','MaterialExpressionScreenPosition','MaterialExpressionCameraPositionWS','MaterialExpressionViewProperty','MaterialExpressionDitherTemporalAA']])


def stem(n):
    return n.startswith(('SM_W06_GaleOak','SM_W06_Carr','SM_W06_Scot','SM_W06_Mantle','SM_W06_Snag1',
                         'SM_W05_Pine','SM_W05_Sapling','SM_West_Range_Oak_'))

def owners():
    data={}
    for a in actors.get_all_level_actors():
        label=a.get_actor_label()
        if not label.startswith('W06_PCG_') or label=='W06_PCG_Embankment':continue
        sizes=Counter()
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            sm=c.static_mesh
            if sm and stem(sm.get_name()) and c.get_instance_count():sizes[sm.get_name()]+=c.get_instance_count()
        if not sizes:continue
        graph=a.get_editor_property('pcg_component').get_graph()
        path=graph.get_path_name().split('.')[0]
        specs=[]
        for node in graph.get_editor_property('nodes'):
            s=node.get_settings()
            if isinstance(s,u.PCGStaticMeshSpawnerSettings):
                for en in s.get_editor_property('mesh_selector_parameters').get_editor_property('mesh_entries'):
                    d=en.get_editor_property('descriptor');m=d.get_editor_property('static_mesh')
                    if m and stem(m.get_name()):specs.append([m.get_name(),str(d.get_editor_property('override_materials'))])
        data[label]=dict(package=a.get_package().get_path_name(),graph=path,counts=sizes,materials=specs,refs=list(map(str,eal.find_package_referencers_for_asset(path,False))))
        print('LENS_OWNER',label,path,sum(sizes.values()),len(specs))
        yield
    dump('lens_owners',data)
    print('LENS_READY',len(data),dirty())


def inspect_stems(a):
    for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
        if c.static_mesh and stem(c.static_mesh.get_name()) and c.get_instance_count():yield c

def centres(a):
    for c in inspect_stems(a):
        name=c.static_mesh.get_name()
        for i in range(c.get_instance_count()):
            t=c.get_instance_transform(i,True)
            if isinstance(t,tuple):t=t[1]
            yield [name,*[round(x,2)for x in xyz(t.translation)],round(t.scale3d.x,4)]

def points():
    d=load('lens_owners');data={}
    cur=current(set(d))
    for k in d:
        data[k]=sorted(centres(cur[k]));yield
    dump('lens_points',data)
    print('LENS_POINTS',sum(map(len,data.values())),dirty())


bucket=dest+'/Uplands/Sight'
bark_path=bucket+'/M_W06_SightBark'
# Dedicated to the outer countryside. Shared embankment, city cliffs and
# original cross-boundary river/lane volumes are intentionally left alone.
layers=('WildBower','WildBraids','WildExposure','WildCanopy','WildSward','GaleHeath','NorthBraes','WaysideToll')
def sightmat():
    import dress_borpassazh_level as base
    from w06_downs import expr
    if not eal.does_directory_exist(bucket):eal.make_directory(bucket)
    if eal.does_asset_exist(bark_path):return u.load_asset(bark_path)
    srcmat='/Game/HOE/World/West/Ashwood/M_W05_Timber'
    m=eal.duplicate_asset(srcmat,bark_path)
    assert m and m!=u.load_asset(srcmat)
    setprops(m,blend_mode=u.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.50,used_with_instanced_static_meshes=True)
    # The arm is 220 cm and the head is 55 cm to camera left. Restrict
    # clipping to the foreground silhouette. Preserve shadow depth.
    depth=base._expr(m,u.MaterialExpressionPixelDepth,-1500,800)
    types=u.MaterialPositionTransformSource
    root=types.TRANSFORMPOSSOURCE_INSTANCE
    target=types.TRANSFORMPOSSOURCE_VIEW
    stem_at=base._expr(m,u.MaterialExpressionConstant3Vector,-2320,1240,constant=u.LinearColor(0,0,148,1))
    transform=base._expr(m,u.MaterialExpressionTransformPosition,-2010,1240,transform_source_type=root,transform_type=target)
    base._link(stem_at,transform,'')
    # Evaluate once per vertex, using the same sample on the stem across
    # the instance. Side-by-side trees therefore do not acquire a cutout.
    amount=expr(m,"""
    float z=Pivot.z;
    float offset=abs(Pivot.x+clamp(z*.25,0.,55.));
    float nearStem=1.-smoothstep(54.,88.,offset);
    return nearStem*(1.-smoothstep(168.,216.,z))*smoothstep(-69.,-15.,z);
    """,u.CustomMaterialOutputType.CMOT_FLOAT1,'Stem across view ray',-1720,1255,Pivot=transform)
    interp=base._expr(m,u.MaterialExpressionVertexInterpolator,-1380,1255)
    base._link(amount,interp,'')
    code="""
    #if SHADOW_DEPTH_SHADER
        return 1.;
    #else
        if(EyeDepth>249.) return 1.;
        float2 p=(GetViewportUV(Parameters)-float2(.422,.59))*float2(3.43,1.);
        float front=(1.-smoothstep(.38,.57,length(p)))*(1.-smoothstep(164.,214.,EyeDepth));
        float hide=max(front,Obstruction*(1.-smoothstep(211.,249.,EyeDepth)));
        if(hide<=0.) return 1.;
        if(hide>=.999) return 0.;
        float noise=frac(52.982 * frac(dot(floor(Parameters.SvPosition.xy),float2(.06711056,.00583715))));
        return hide>noise ? 0. : 1.;
    #endif
    """
    gate=expr(m,code,u.CustomMaterialOutputType.CMOT_FLOAT1,'W06 shoulder occlusion',-1010,801,EyeDepth=depth,Obstruction=interp)
    assert u.MaterialEditingLibrary.connect_material_property(gate,'',u.MaterialProperty.MP_OPACITY_MASK)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m

def graph_for(k):
    return bucket+'/PCG_W06_View'+k

def build():
    m=sightmat()
    d=load('lens_owners')
    print('LENS_MAT',m.get_name(),dirty())
    yield
    for short in layers:
        k='W06_PCG_'+short
        a=d[k];original=a['graph'];path=graph_for(short)
        assert original.startswith(dest+'/') and a['refs']==[a['package']]
        if eal.does_asset_exist(path):continue
        g=eal.duplicate_asset(original,path)
        assert g and g!=u.load_asset(original)
        hits=set()
        for node in g.get_editor_property('nodes'):
            s=node.get_settings()
            if not isinstance(s,u.PCGStaticMeshSpawnerSettings):continue
            sel=s.get_editor_property('mesh_selector_parameters')
            entries=list(sel.get_editor_property('mesh_entries'))
            changed=False
            for en in entries:
                desc=en.get_editor_property('descriptor');mesh=desc.get_editor_property('static_mesh')
                if not mesh or not stem(mesh.get_name()):continue
                assert mesh.get_material(0).get_name()=='M_W05_Timber' and not desc.get_editor_property('override_materials')
                setprops(desc,override_materials=[m])
                setprops(en,descriptor=desc)
                hits.add(mesh.get_name());changed=True
            if changed:setprops(sel,mesh_entries=entries)
        assert set(a['counts'])<=hits
        g.force_notification_for_editor()
        assert eal.save_loaded_asset(g,False)
        print('LENS_GRAPH',short,len(hits))
        yield
    print('LENS_BUILT',dirty())


def raw_count(a):
    d=Counter()
    for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
        if c.static_mesh and c.get_instance_count():
            d[c.static_mesh.get_name()]+=c.get_instance_count()
    return d

def checks(a,mat):
    counts=Counter()
    for c in inspect_stems(a):
        if c.get_material(0)!=mat:return {}
        if c.get_num_materials()>1:assert c.get_material(1)==c.static_mesh.get_material(1)
        counts[c.static_mesh.get_name()]+=c.get_instance_count()
    return counts

def bind():
    d=load('lens_owners');pts=load('lens_points')
    active=current(set(d));mat=u.load_asset(bark_path)
    assert mat
    results={}
    for short in layers:
        before=dirty();k='W06_PCG_'+short
        a=active[k];info=d[k];ctrl=a.get_editor_property('pcg_component')
        g=u.load_asset(graph_for(short));old=u.load_asset(info['graph'])
        assert g and old and a.get_package().get_path_name()==info['package']
        assert ctrl.get_graph() in (g,old) and not ctrl.get_editor_property('is_component_partitioned')
        total=raw_count(a)
        if ctrl.get_graph()==old:
            assert info['package'] not in before
            assert sorted(centres(a))==pts[k]
            a.modify();ctrl.modify()
            ctrl.set_graph(g);ctrl.generate(True)
            for i in range(120):
                yield
                if ctrl.get_editor_property('generated')and raw_count(a)==total and checks(a,mat)==info['counts']:break
            else:
                print('LENS_REJECT',short,raw_count(a)==total,checks(a,mat),ctrl.get_editor_property('generated'))
                ctrl.set_graph(old);ctrl.generate(True)
                for _ in range(24):yield
                if raw_count(a)==total and sorted(centres(a))==pts[k]:commit([a],before)
                raise RuntimeError(short)
            for j in range(6):yield
            if sorted(centres(a))!=pts[k]:
                ctrl.set_graph(old);ctrl.generate(True)
                for j in range(24):yield
                if raw_count(a)==total and sorted(centres(a))==pts[k]:commit([a],before)
                raise RuntimeError('Unexpected reseed '+short)
            commit([a],before)
        assert checks(a,mat)==info['counts'] and sorted(centres(a))==pts[k]
        assert info['package'] not in dirty()
        results[k]=dict(trees=len(pts[k]),graph=g.get_name(),unchanged=True,all_instances=sum(raw_count(a).values()))
        dump('lens_bound',results)
        print('LENS_SAVED',short,len(pts[k]),dirty()-before)
        yield
    print('LENS_FINISH',sum(b['trees']for b in results.values()),dirty())


def play(key):
    camera=test_et20.ws.get_level_viewport_camera_info()
    try:
        for part in (('Scot','Carr','Oak') if key=='More' else (key,)):
            job=Orbit(part)
            while not job.done:yield
            for _ in range(10):yield
    finally:
        test_et20.ws.set_level_viewport_camera_info(*camera)
    print('LENS_EXIT',key,dirty())

class Orbit(Visit):
    def walk(self,w):
        for j in range(24):yield
        gs=u.GameplayStatics;hero=gs.get_player_pawn(w,0)
        if gs.is_game_paused(w):gs.set_game_paused(w,False)
        if hero.get_attach_parent_actor():hero.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
        pc=gs.get_player_controller(w,0);mv=hero.character_movement
        cam=gs.get_player_camera_manager(w,0)
        h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()[1]
        species={'Scot':(-982020.8,697925.4),'Carr':(-982312.4,692031.7),'Oak':(-985540.6,696148.3)}
        x,y,yaw=-983250.,698250.,-38.
        if self.site in species:
            sx,sy=species[self.site]
            x,y,yaw=sx+145,sy-36,0.
        z,n=shot(world,x,y,34000,-6000)
        assert n.startswith('Landscape')
        mv.stop_movement_immediately()
        hero.set_actor_location(u.Vector(x,y,z+h+5.),False,True)
        hero.set_actor_rotation(u.Rotator(yaw=yaw),True)
        pc.set_control_rotation(u.Rotator(yaw=yaw,pitch=-7.))
        mv.set_movement_mode(u.MovementMode.MOVE_FALLING)
        for i in range(149):yield
        for j in range(7):
            if at_feet(w,x,y,z)[0]>1140:break
            for i in range(45):yield
        pos=xyz(hero.get_actor_location())
        if self.site not in species:assert dist(pos,load('edge_perf_steady')['samples']['Coppice']['position'])<2,pos
        else:assert dist(pos[:2],(x,y))<20,(pos,x,y)
        check=defaultdict(int)
        for c in u.ObjectIterator(u.InstancedStaticMeshComponent):
            o=c.get_owner()
            if not o or o.get_world()!=w or not c.static_mesh or not c.get_instance_count():continue
            if c.get_material(0) and c.get_material(0).get_name()=='M_W06_SightBark':
                check[c.static_mesh.get_name()]+=c.get_instance_count()
        expected=Counter()
        original=load('lens_owners')
        for layer in layers:
            expected.update(original['W06_PCG_'+layer]['counts'])
        print('LENS_GAME',pos,sum(check.values()),check.get('SM_W06_GaleOak2',0))
        assert check==expected,(check,expected)
        if self.site in species:
            # One PIE session per location keeps the character's spawn transform stable.
            trials=load('lens_species') if (src/'lens_species.json').is_file() else {}
            name=self.site
            for view,az in [('Behind',0),('Side',78),('Front',180)]:
                pc.set_control_rotation(u.Rotator(yaw=az,pitch=-7.))
                for _ in range(19):yield
                eye=xyz(cam.get_camera_location())
                f=src/('W06Lens'+name+view+'.png')
                u.SystemLibrary.execute_console_command(w,'Shot -nosuffix filename='+f.as_posix(),pc)
                for _ in range(6):yield
                trials[name+view]=[pos,eye]
                print('LENS_TREE',name,view,round(dist(eye,pos),1))
            dump('lens_species',trials)
            return
        data={}
        for i,angle in enumerate([yaw,yaw+52,yaw-56,yaw+146]):
            pc.set_control_rotation(u.Rotator(yaw=angle,pitch=-7.))
            for j in range(21):yield
            eye=xyz(cam.get_camera_location())
            err=dist(eye,load('edge_eyes')[str(i)][0])
            data[str(i)]=dict(camera=eye,angle=angle,error=err)
            print('LENS_ANGLE',i,angle,err)
            shotfile=src/('W06Lens'+self.site+str(i)+'.png')
            u.SystemLibrary.execute_console_command(w,'Shot -nosuffix filename='+shotfile.as_posix(),pc)
            for _ in range(7):yield
        jumps=[]
        for i in range(91):
            pc.set_control_rotation(u.Rotator(yaw=yaw+i*4,pitch=-7.))
            yield
            jumps.append(dist(xyz(cam.get_camera_location()),pos))
        dump('lens_game'+self.site,dict(target=pos,models=check,views=data,orbit=jumps))
        print('LENS_TURN',self.site,len(jumps),min(jumps),max(jumps))
        assert max(jumps)-min(jumps)<.1 and max(t['error']for t in data.values())<.1
