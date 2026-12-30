"""West W06. Pre-Fall fort on the outer promontory, after ref-47."""
from w06_fen import *
from w06_wild import bird,Visit
from w06_watch import boot,forge,make,lights,pt,turn,move,swap,commit,dirty,current,check,xyz,pos,load,dump,Trial,test_et20,world,actors,editor
from place_violet import spawn
import importlib,random,time,traceback
from pathlib import Path
C=(-1356000,617600,-1260)
def at(x,y,z):return [C[0]+x*100,C[1]+y*100,C[2]+z*100]
names={'W06_Headland','W06_Shepherd','Place_HeadlandRuin'}
def run(cmd):
    if cmd.startswith('moor'):
        import w06_moor
        yield from importlib.reload(w06_moor).run(cmd[4:])
    if cmd=='survey':survey()
    if cmd=='mask':
        import w06_wild
        assert (src/'cape_raised.json').exists()
        yield from importlib.reload(w06_wild).mask_region('SeaRun','Headland','Headland',[(-1350600,619600,13500)])
    if cmd=='ground':
        u.SystemLibrary.execute_console_command(world,'DEFER py '+(Path(__file__).parent/'raise_w06_cape.py').as_posix())
    if cmd=='rock':yield from rock()
    if cmd=='stone':yield from stone()
    if cmd=='roots':yield from roots()
    if cmd=='bridge':yield from bridge()
    if cmd=='house':yield from house()
    if cmd=='yard':yield from yard()
    if cmd=='facing':yield from facing()
    if cmd=='fields':yield from fields()
    if cmd=='views':yield from views()
    if cmd=='check':checkway(world)
    if cmd=='relief':yield from relief()
    if cmd=='rear':yield from rear()
    if cmd=='round':yield from rounding()
    if cmd=='opening':yield from opening()
    if cmd=='audit':audit()
    if cmd=='fragments':yield from fragments()
    if cmd=='stills':yield from stills()
    if cmd=='tide':yield from tide()
    if cmd=='fissures':yield from fissures()
    if cmd=='focus':focus()
    if cmd in ('pie','croft','tidewalk','climb','return'):
        view=test_et20.ws.get_level_viewport_camera_info()
        try:
            t=Crossing(cmd)
            while not t.done:yield
        finally:test_et20.ws.set_level_viewport_camera_info(*view)
    yield
def survey():
    data={}
    for a in actors.get_all_level_actors():
        x,y,z=pos(a);k=a.get_actor_label();x=(x-C[0])/100;y=(y-C[1])/100
        if not (-100<x<420 and -172<y<128) and k not in names:continue
        c=a.get_component_by_class(u.StaticMeshComponent)
        data[k]=[x,y,z,a.get_class().get_name(),c.static_mesh.get_name() if c and c.static_mesh else '',xyz(a.get_actor_bounds(False)[1])]
    dump('cape_live',data)
    for k in names:
        a=current({k})[k]
        print('CAPE_RES',k,data[k],a.get_package().get_path_name(),[c.get_class().get_name() for c in a.get_components_by_class(u.ActorComponent)][:12])
    from sculpt_w05_basin import owner
    land,fam=owner()
    print('CAPE_PROXY',[(k,v.get_name())for k,v in fam.items()if '_504_6_11_' in v.get_name()])
    print('CAPE_LIVE',len(data),dirty())


def kit():
    import w06_cliffkit
    mod=importlib.reload(w06_cliffkit)
    mod.init()
    return mod
def material(key,parent,expression,prop,inputs):
    import dress_borpassazh_level as base
    path=dest+'/M_W06_'+key
    if eal.does_asset_exist(path):return u.load_asset(path)
    m=eal.duplicate_asset(art.pal[parent].get_path_name().split('.')[0],path)
    node=base._expr(m,u.MaterialExpressionCustom,-205,1018,code=expression,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,description=key)
    pins=[]
    for name in inputs:
        p=u.CustomInput();p.set_editor_property('input_name',name);pins.append(p)
    node.set_editor_property('inputs',pins)
    for i,(name,cls) in enumerate(inputs.items()):base._link(base._expr(m,cls,-729,947+145*i),node,name)
    assert u.MaterialEditingLibrary.connect_material_property(node,'',prop)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    print('CAPE_MATERIAL',key)
    return m
def magic():
    import dress_borpassazh_level as base
    from violet_finishes import coat
    old=base.MAT_DIR
    try:
        art.pal['Nightglass']=coat('Nightglass',(.003,.005,.009),(.032,.039,.046),False,.32,.49)
        yield
        art.pal['Seam']=material('Seam','Nightglass',
            'float pulse=sin(Tick*1.72+Place.z*.019+Place.x*.006); return float3(.088,.69,1.0)*(.72+pow(saturate(.54+.46*pulse),3.)*3.1);',
            u.MaterialProperty.MP_EMISSIVE_COLOR,dict(Tick=u.MaterialExpressionTime,Place=u.MaterialExpressionWorldPosition))
        yield
        # The red channel is constant across one fragment, including its joints.
        art.pal['Flight']=material('Flight','PortDampStone',
            'float phase=RockTint.r*35.2; float t=Tick*(.35+.24*RockTint.r)+phase; return float3(sin(.86*t)*7.4,cos(.74*t)*6.8,sin(t)*29.+cos(1.71*t)*5.);',
            u.MaterialProperty.MP_WORLD_POSITION_OFFSET,dict(Tick=u.MaterialExpressionTime,RockTint=u.MaterialExpressionVertexColor))
        yield
    finally:base.MAT_DIR=old

def rock():
    assert (src/'cape_raised.json').exists()
    k=kit();before=dirty()
    forge('CapeGneiss',k.cliffs())
    yield
    yield from make([('CapeGneiss','CapeGneiss',C,0,True)],before,'cape_rock')
    print('CAPE_GNEISS',dirty()-before)
    yield from magic()


def retrofit(edits,before):
    need=set(edits)
    cur=current(need);check(cur,need,before)
    batch=[]
    for key,(mesh,p,t) in edits.items():
        a=cur[key]
        if mesh:swap(a,mesh,batch)
        if math.dist(pos(a),p)>.15 or abs(a.get_actor_rotation().yaw-t)>.05:
            move(a,p,t)
            if a not in batch:batch.append(a)
        print('CAPE_SET',key,xyz(a.get_actor_scale3d()),pos(a),a.static_mesh_component.get_collision_profile_name() if mesh else '')
    commit(batch,before)
def stone():
    k=kit();before=dirty()
    for name,fn in [('CapeGate',k.gate),('CapeCourt',k.highcourt)]:
        forge(name,fn());yield
    retrofit({'W06_Headland':('CapeGate',C,0),'Place_HeadlandRuin':(None,at(0,-3,.4),0)},before)
    yield from make([('CapeCourt','CapeCourt',C,0,True)],before,'cape_court')
    print('CAPE_GATE',dirty()-before)


def panoramas():
    return [bird('CapeGate',at(-1,0,5.2),at(-3.8,43,3.8),80),
            bird('CapeSea',at(-16,1,-7),at(-65,67,5),75),
            bird('CapeCroft',at(21,2,3.6),at(13,20,3.2),70),
            bird('CapeBreach',at(-8,1,10.6),at(-7,22,6),84),
            bird('CapeView',at(2,-4,-1),at(37,87,48),78)]
def focus():
    test_et20.ws.set_level_viewport_camera_info(*look(*bird('CapeSpan',at(0,0,4.59),at(-6.43,46,3.62),79)[1:4]))
def views():
    focus()
    yield from frames('',panoramas())


def roots():
    k=kit();before=dirty()
    for name,fn in [('CapeVein',k.tendrils),('CapeFlight',k.flight)]:
        forge(name,fn());yield
    yield from make([('CapeVein','CapeVein',C,0,True),('CapeFlight','CapeFlight',C,0,False)],before,'cape_vein')
    print('CAPE_VEIN',dirty()-before)


def bridge():
    k=kit();before=dirty();data=load('cape_site')
    for name,fn in [('CapeWay',k.walkway),('CapeHeath',k.fieldskin)]:
        forge(name,fn(data));yield
    yield from make([('CapeWay','CapeWay',C,0,True),('CapeHeath','CapeHeath',C,0,False)],before,'cape_route')
    lights({'W06_CapeWatchlamp'+str(i):(at(x,y,2.75-y*.025),454,584)for i,(x,y) in enumerate([(2.09,31),(-2.09,8)])},before)
    print('CAPE_WAY',dirty()-before)
    yield from views()


def facing():
    import dress_borpassazh_level as base
    from violet_finishes import coat
    k=kit();before=dirty()
    old=base.MAT_DIR
    try:
        # Closely related limestone tones, restricted to these individual actors.
        pale=coat('CapeGris',(.121,.112,.094),(.352,.328,.277),False,.79,0)
        yield
        green=coat('CapeMarl',(.098,.095,.074),(.29,.284,.221),False,.86,0)
        yield
    finally:base.MAT_DIR=old
    changes={'PortDampStone':pale,'PortPewter':pale,'PortLichen':green,'PortCinder':green,'Reef':pale}
    keys={'W06_Headland','W06_CapeCourt','W06_CapeWay'}
    cur=current(keys);check(cur,keys,before);pending=[]
    for name in keys:
        a=cur[name];c=a.static_mesh_component;slots=list(c.get_material_slot_names())
        print('CAPE_SLOTS',name,[str(s) for s in slots])
        for i,s in enumerate(slots):
            mat=changes.get(str(s))
            if mat and mat!=c.get_material(i):
                if a not in pending:
                    a.modify();c.modify();pending.append(a)
                c.set_material(i,mat)
    commit(pending,before)
    print('CAPE_STONE',dirty()-before)


def fields():
    k=kit();before=dirty()
    forge('CapeTurf',k.fieldskin(load('cape_site')))
    retrofit({'W06_CapeHeath':('CapeTurf',C,0)},before)
    yield
    spec={'Heather':(438,'Ling2 Ling3 @Heather Ling2'),'Shingle':(531,'Slate0 Slate1 @Gravel @Pebbles Felt'),'Thorn':(410,'Briar0 Briar1 @Briar'),'Tufts':(227,'Ling0 Ling1 @Heather @Wildflower'),'Sward':(201,'@Sedge @Wildflower @Sedge Felt'),'Windbreak':(1300,'@Pinelet @Pine #Oak_A #Oak_C')}
    yield from scatter('GaleHeath','cape_sown',load('cape_plants'),spec,before,{'Windbreak','Thorn'})
    print('CAPE_MOOR',dirty()-before)


def checkway(w,hero=None):
    radius,half=(hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size() if hero else (42.,96.))
    args=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[hero]if hero else [],u.DrawDebugTrace.NONE,False]
    def obj(hit):
        el=next((v for v in hit.to_tuple() if isinstance(v,u.PrimitiveComponent)),None)
        return el.get_owner().get_actor_label() if el else '?'
    def unwrap(hit):return hit[1] if isinstance(hit,tuple)else hit
    errors=[];n=0;distance=0
    for name,rows in routes().items():
        prev=None
        for a,b in zip(rows,rows[1:]):
            steps=math.ceil(math.dist(a,b)/.23);distance+=math.dist(a,b)
            for i in range(steps):
                x,y,z=[f+(t-f)*i/steps for f,t in zip(a,b)]
                p=u.Vector(*at(x,y,z));n+=1
                hit=unwrap(u.SystemLibrary.line_trace_single(w,p+u.Vector(0,0,61),p-u.Vector(0,0,56),*args))
                if not hit:
                    errors.append([name,x,y,'gap']);prev=None;continue
                ground=hit.to_tuple()[4].z
                if abs(ground-p.z)>33:errors.append([name,x,y,'floor',obj(hit),ground-p.z])
                if prev:
                    if abs(ground-prev.z)>30:errors.append([name,x,y,'step',ground-prev.z,obj(hit)])
                    # Check risers independently from headroom. The capsule extends into
                    # the nosing of the next stair on an incline, well beyond its centre.
                    lift=max(ground,prev.z)+half+(min(30.,hero.character_movement.max_step_height if hero else 30.) if name=='tidewalk' else 19.)
                    block=unwrap(u.SystemLibrary.capsule_trace_single(w,u.Vector(prev.x,prev.y,lift),u.Vector(p.x,p.y,lift),radius,half,*args))
                    if block:errors.append([name,x,y,'block',obj(block)])
                prev=u.Vector(p.x,p.y,ground)
    where='pie'if hero else 'edit'
    dump('cape_scan_'+where,dict(samples=n,errors=errors,length=distance,radius=radius,half=half))
    print('CAPE_WALK',where,n,round(distance,1),len(errors),errors[:2])
    return len(errors)
class Crossing(Visit):
    def walk(self,w):
        for i in range(21):yield
        hero=u.GameplayStatics.get_player_pawn(w,0)
        if u.GameplayStatics.is_game_paused(w):u.GameplayStatics.set_game_paused(w,False)
        if hero.get_attach_parent_actor():hero.detach_from_actor(*([u.DetachmentRule.KEEP_WORLD]*3))
        r,h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
        paths=routes()
        if self.site=='climb':paths['climb']=list(reversed(paths['tidewalk']))+paths['bridge'][3:44]
        if self.site=='return':paths['return']=paths['tidewalk']+list(reversed(paths['tidewalk']))[1:]+paths['bridge'][3:44]
        paths['through']=list(reversed(paths['trail']))+list(reversed(paths['bridge']))[4:]
        paths['croft']=paths['foot'][:-2]+[[22+x,2+y,2.1-.158*j]for j in range(10,-1,-1)for x,y in [turn((0,3.675+j*.36),28)]]+[[22,2,2.1]]
        label='through' if self.site=='pie' else self.site
        yield from self.travel(w,hero,h,paths[label],label)
    def travel(self,w,hero,h,path,label):
        v=hero.character_movement
        v.stop_movement_immediately()
        hero.set_actor_location(u.Vector(*at(*path[0]))+u.Vector(0,0,h+30),False,True)
        v.set_movement_mode(u.MovementMode.MOVE_FALLING)
        for i in range(49):yield
        checks=checkway(w,hero)
        n=1;since=0;dist=0.;start=u.GameplayStatics.get_time_seconds(w);drift=0.;trace=[]
        for i in range(11500):
            p=hero.get_actor_location()
            x,y,z=[(v-t)/100 for v,t in zip(xyz(p),C)]
            while n<len(path) and math.hypot(path[n][0]-x,path[n][1]-y)<1.07:
                dist+=math.dist(path[n-1],path[n]);n+=1;since=i
                if n%100==0:print('CAPE_MARCH',n,round(dist,2),x,y,z)
            if n==len(path):break
            dx=path[n][0]-x;dy=path[n][1]-y;L=math.hypot(dx,dy)
            drift=max(drift,L)
            if i%7==0:trace.append([n,x,y,z,str(v.movement_mode)])
            if i-since>132 or L>5.6 or u.GameplayStatics.get_time_seconds(w)-start>210:break
            hero.add_movement_input(u.Vector(dx/L,dy/L,0),1.,True)
            yield
        v.stop_movement_immediately()
        report=dict(success=n==len(path),nodes=n,total=len(path),distance=round(dist,2),end=[round(v,2)for v in [x,y,z]],scan=checks)
        print('CAPE_CROSSING',label,report)
        dump('cape_pie_'+label,dict(report=report,trace=trace))


def house():
    k=kit();before=dirty()
    forge('CapeCroft',k.cottage());yield
    retrofit({'W06_Shepherd':('CapeCroft',at(22,2,2.1),28)},before)
    lights({'W06_CapeHearth':(at(22.91,1.52,3.8),226,517),'W06_CapePorch':(at(19.89,6.21,4.27),81,545)},before)
    checkway(world)
    print('CAPE_CROFT',dirty()-before)


def yard():
    k=kit();before=dirty();data=load('cape_site')
    for name,fn in [('CapeFold',k.enclosure),('CapeFlock',k.flock)]:
        forge(name,fn(data));yield
    yield from make([('CapeFold','CapeFold',C,0,True),('CapeFlock','CapeFlock',C,0,False)],before,'cape_yard')
    print('CAPE_YARD',dirty()-before)
    checkway(world)
    yield from views()


def relief():
    field=[]
    args=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False]
    for y in range(-91,20):
        row=[]
        for x in range(-58,12):
            hit=u.SystemLibrary.line_trace_single(world,u.Vector(*at(x,y,29)),u.Vector(*at(x,y,-44)),*args)
            if isinstance(hit,tuple):hit=hit[1]
            row.append(round((hit.to_tuple()[4].z-C[2])/100,2)if hit else -46)
        field.append(row)
        if y%12==0:yield
    dump('cape_relief',field)
    print('CAPE_RELIEF',len(field))


def fissures():
    import dress_borpassazh_level as base
    from violet_finishes import coat
    before=dirty();k=kit()
    old=base.MAT_DIR
    try:art.pal['VeinBark']=coat('VeinBark',(.016,.017,.024),(.087,.094,.108),False,.47,.21)
    finally:base.MAT_DIR=old
    yield
    forge('CapeRoots',k.tendrils());yield
    retrofit({'W06_CapeVein':('CapeRoots',C,0)},before)
    print('CAPE_FISSURES',dirty()-before)


def rear():
    k=kit();before=dirty()
    forge('CapePostern',k.highcourt(True))
    yield
    retrofit({'W06_CapeCourt':('CapePostern',C,0)},before)
    yield from facing()
    print('CAPE_POSTERN',dirty()-before)


def tide():
    k=kit();before=dirty()
    steps=load('cape_stair')
    forge('CapeEbb',k.tide(steps));yield
    yield from make([('CapeEbb','CapeEbb',C,0,True)],before,'cape_ebb')
    lamps={}
    for i in [68,121,174,227,269]:
        x,y,z=steps[i];a,b,_=steps[i+1]
        f,g=turn((0,1.03*(-1 if i%2 else 1)),math.degrees(math.atan2(b-y,a-x)))
        lamps['W06_CapeStairLamp'+str(i)]=(at(x+f,y+g,z+1.49),58.,445.)
    lights(lamps,before)
    print('CAPE_TIDE',dirty()-before)
    checkway(world)
    yield from frames('',[bird('CapeStair',at(-19,-44,-10),at(-49,-104,9),72),bird('CapeEbb',at(-42.45,-52.55,-29.65),at(-57,-56,-28.61),76)])
def routes():
    paths=load('bends_walk' if (src/'moor_bends_live.json').exists()else 'cape_walk')
    if (src/'watch_cape_ebb_actors.json').is_file():
        stair=load('cape_stair')
        # The first two metres of the return are paved over the end of the earlier track.
        for p in paths['bridge']:
            if p[1]<=stair[0][1]:
                p[2]=max(p[2],min(stair[:9],key=lambda row:abs(row[1]-p[1]))[2])
        paths['tidewalk']=stair
    return paths


def fragments():
    k=kit();before=dirty()
    forge('CapeTalus',k.talus(load('cape_broken')));yield
    forge('CapeByre',k.enclosure(load('cape_site')));yield
    yield from make([('CapeTalus','CapeTalus',C,0,True)],before,'cape_fragments')
    retrofit({'W06_CapeFold':('CapeByre',C,0)},before)
    print('CAPE_FRAGMENTS',dirty()-before)
    checkway(world)
def stills():
    focus()
    yield from frames('',[bird('CapeFlightA',at(-7.3,1,14.4),at(-5.84,21,11.4),54),
        bird('CapeTide',at(-42.45,-52.55,-29.89),at(-54.1,-48.96,-25.1),73),
        bird('CapeSteps',at(-17,-44,-11),at(-41,-99,18),75),
        bird('CapeFlightB',at(-7.3,1,14.4),at(-5.84,21,11.4),54),
        bird('CapeCoast',at(-14,1,-7.3),at(-74,82,3.5),68),
        bird('CapeSpan',at(0,0,4.59),at(-6.43,46,3.62),79),
        bird('CapeHeights',at(2,-7,-4),at(-59,102,45),71),
        bird('CapeApproach',at(-1,0,5.1),at(1.88,40,2.31),85)])
    print('CAPE_FRAMES',dirty())


def rounding():
    k=kit();before=dirty()
    steps=load('cape_stair')
    forge('CapeEbbLanding',k.tide(steps));yield
    retrofit({'W06_CapeEbb':('CapeEbbLanding',C,0)},before)
    i=174;x,y,z=steps[i];a,b,_=steps[i+1]
    f,g=turn((0,1.03),math.degrees(math.atan2(b-y,a-x)))
    retrofit({'W06_CapeStairLamp174':(None,at(x+f,y+g,z+1.49),0)},before)
    lights({'W06_CapeSill':(at(-44.15,-52.25,-30.8),22,302)},before)
    print('CAPE_LANDING',dirty()-before)
    checkway(world)
    yield from frames('',[bird('CapeSill',at(-46.1,-52.64,-31.97),at(-40.31,-52.64,-28.64),84),
        bird('CapeTidalGate',at(-42.48,-52.69,-29.81),at(-51.11,-53.04,-27.58),81)])


def opening():
    k=kit();before=dirty()
    forge('CapeTidePool',k.cliffs(True));yield
    retrofit({'W06_CapeGneiss':('CapeTidePool',C,0)},before)
    print('CAPE_POOL',dirty()-before)
    checkway(world)
    focus()
    yield from frames('',[bird('CapeSill',at(-46.1,-52.64,-31.97),at(-40.31,-52.64,-28.64),84),
        bird('CapeTidalGate',at(-42.48,-52.69,-29.81),at(-51.11,-53.04,-27.58),81),
        bird('CapeSpan',at(0,0,4.59),at(-6.43,46,3.62),79),
        bird('CapeCoast',at(-14,1,-7.3),at(-74,82,3.5),68)])
    audit()
def audit():
    before=dirty()
    records={'W06_Headland':'CapeGate','W06_Shepherd':'CapeCroft','W06_CapeCourt':'CapePostern','W06_CapeGneiss':'CapeTidePool','W06_CapeVein':'CapeRoots','W06_CapeFlight':'CapeFlight','W06_CapeWay':'CapeWay','W06_CapeFold':'CapeByre','W06_CapeFlock':'CapeFlock','W06_CapeTalus':'CapeTalus','W06_CapeHeath':'CapeTurf','W06_CapeEbb':'CapeEbbLanding'}
    if (src/'moor_bends_live.json').exists():
        records.update(W06_Headland='CapeGateLime',W06_CapeCourt='CapeWardLime',W06_CapeHeath='CapeBench',W06_CapeBends='CapeBends')
    needed=set(records)|{'Place_HeadlandRuin','W06_PCG_GaleHeath'}
    cur=current(needed);check(cur,needed,before)
    report={}
    for key,expected in records.items():
        a=cur[key];c=a.static_mesh_component
        assert c.static_mesh.get_name()=='SM_W06_'+expected,key
        assert all(c.get_material(i)for i in range(c.get_num_materials())),key
        report[key]=[pos(a),expected,str(c.get_collision_profile_name()),a.get_package().get_path_name()]
    assert math.dist(pos(cur['Place_HeadlandRuin']),at(0,-3,.4))<.5
    pcg=cur['W06_PCG_GaleHeath'].get_editor_property('pcg_component').get_graph()
    dump('cape_final',dict(actors=report,pcg=pcg.get_path_name(),relief=load('cape_raised'),walk=load('cape_scan_edit')))
    print('CAPE_VERIFIED',len(records),pcg.get_name(),dirty())

