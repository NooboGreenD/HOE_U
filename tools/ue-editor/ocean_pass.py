from place_w06_basin import *
import struct
sea_dir=Path(__file__).resolve().parents[2]/'HOE/Saved/Sea'
wet=[(-496877,995104),(-496877,1050000),(3000000,0),(-5000000,0),(12300000,4000000)]
dry=[(-496877,960000),(0,0),(7000000,-1000000),(2998310,-2627233)]
key='Sea_Physics'
def verify(v):
    q=lambda x,y,z:v.contains_water(u.Vector(x,y,z))
    for x,y in wet:
        assert q(x,y,-4510) and not q(x,y,-4490),(x,y,v.get_actor_bounds(False))
    for x,y in dry:
        assert not q(x,y,-4600),(x,y)
    assert not q(13510000,0,-4510)
    print('OCEAN_TEST bounds OK',v.get_actor_bounds(False))

def apply_ocean():
    keys={'Sea','W06_TidalWater','W06_SurfaceDrift'}
    cur=current(keys|{key})
    before=dirty()
    check(cur,keys|({key} if key in cur else set()),before)
    a,old,drift=cur['Sea'],cur['W06_TidalWater'],cur['W06_SurfaceDrift']
    assert pos(a)==[3500000.,-1200000.,-4500.] and old.actor_has_tag('W06_TidalWater')
    assert drift.actor_has_tag('W06') and drift.static_mesh_component.get_collision_profile_name()==u.Name('NoCollision')
    mesh=u.load_asset('/Game/HOE/World/Sea/SM_SeaCoast')
    assert mesh and mesh.get_material(0).get_name()=='M_OpenSea'
    edges=[u.Vector2D(x,y) for x,y in struct.iter_unpack('<dd',(sea_dir/'edges.bin').read_bytes())]
    assert len(edges)>1000 and not len(edges)%2
    print('OCEAN_CUT installing',len(edges)//2,len(before))
    loc=u.Vector(3500000,-1200000,-104500)
    v=cur.get(key) or actors.spawn_actor_from_class(u.HoeSeaVolume,loc)
    assert isinstance(v,u.HoeSeaVolume)
    v.modify()
    v.set_actor_label(key)
    v.set_editor_property('is_spatially_loaded',False)
    v.set_editor_property('tags',['HOE_OpenSea'])
    v.set_actor_location(loc,False,True)
    v.set_actor_scale3d(u.Vector(1,1,1))
    o,e=v.get_actor_bounds(False)
    assert min(e.x,e.y,e.z)>0,(o,e)
    v.set_actor_scale3d(u.Vector(1e7/e.x,1e7/e.y,1e5/e.z))
    v.set_editor_property('fluid_friction',1.8)
    v.set_editor_property('priority',45)
    v.set_editor_property('water_volume',True)
    v.get_component_by_class(u.BrushComponent).set_visibility(False,False)
    assert v.set_coastlines(edges)
    verify(v)
    a.modify()
    c=a.static_mesh_component
    c.modify()
    a.set_actor_scale3d(u.Vector(1,1,1))
    c.set_static_mesh(mesh)
    c.set_material(0,mesh.get_material(0))
    c.set_collision_profile_name('NoCollision')
    c.set_cast_shadow(False)
    o,e=a.get_actor_bounds(False)
    assert abs(e.x-1.e7)<5 and abs(e.y-1.e7)<5 and abs(o.z+4500)<1
    # Keep the original local actors reversible but out of rendering and physics.
    old.modify()
    old.set_editor_property('water_volume',False)
    old.set_actor_enable_collision(False)
    old.set_editor_property('priority',0)
    drift.modify()
    drift.set_actor_location(u.Vector(-496877,995104,-4498),False,True)
    drift.static_mesh_component.modify()
    drift.static_mesh_component.set_visibility(False,False)
    drift.set_actor_hidden_in_game(True)
    commit([v,a,old,drift],before)
    print('OCEAN_SAVE',key,c.get_material(0).get_name(),dirty()-before)

class SeaTrial(Trial):
    def tick(self,dt):
        if self.status=='exit':return super().tick(dt)
        try:
            assert time.monotonic()-self.began<325
            w=test_et20.ws.get_game_world()
            if not w:return
            self.frame+=1
            if self.frame<24:return
            if self.frame==24:self.seq=self.probe(w)
            next(self.seq)
            return
        except StopIteration:pass
        except Exception:u.log_error(traceback.format_exc())
        self.status='exit'
        editor.editor_request_end_play()
    def probe(self,w):
        v,=u.GameplayStatics.get_all_actors_of_class(w,u.HoeSeaVolume)
        verify(v)
        player=u.GameplayStatics.get_player_character(w,0)
        factory=u.get_default_object(u.GameplayStatics)
        def place(x,y,z):
            tr=u.Transform(location=u.Vector(x,y,z))
            scale=u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT
            p=factory.call_method('BeginDeferredActorSpawnFromClass',(w,player.get_class(),tr,u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,None,scale))
            factory.call_method('FinishSpawningActor',(p,tr,scale))
            m=p.character_movement
            m.set_editor_property('run_physics_with_no_controller',True)
            if not m.is_swimming():m.set_movement_mode(u.MovementMode.MOVE_FALLING)
            return p
        probes=[place(x,y,-4290) for x,y in wet]
        deep=place(3000000,1500,-5100)
        below=[place(x,y,-4600) for x,y in dry]
        print('OCEAN_TEST actors',len(probes),len(below),probes[0].get_class().get_name())
        start=u.GameplayStatics.get_time_seconds(w)
        while u.GameplayStatics.get_time_seconds(w)-start<4.5:
            for p in probes:
                if p.character_movement.is_swimming():p.add_movement_input(u.Vector(0,1,0),1.,True)
            for p in below:
                assert not p.character_movement.is_swimming(),pos(p)
            yield
        ok=0
        for (x,y),p in zip(wet,probes):
            m=p.character_movement
            a,b,z=pos(p)
            good=m.is_swimming() and abs(z+4532)<75 and b>y+50 and abs(x-a)<100
            ok+=int(good)
            print('OCEAN_TEST swim',x,y,pos(p),m.get_editor_property('movement_mode'),good)
        print('OCEAN_TEST rise',pos(deep),deep.character_movement.is_swimming())
        rise=deep.character_movement.is_swimming() and abs(pos(deep)[2]+4532)<75
        for (x,y),p in zip(dry,below):
            m=p.character_movement
            print('OCEAN_TEST land',x,y,pos(p),m.is_swimming())
            assert not m.is_swimming()
        print('OCEAN_TEST end',ok,len(wet),rise)
        assert ok==len(wet) and rise

def run(mode):
    world=test_et20.ws.get_editor_world()
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    if mode=='oceanview':
        ws=test_et20.ws
        loc,rot=ws.get_level_viewport_camera_info()
        try:
            editor.editor_set_game_view(True)
            u.SystemLibrary.execute_console_command(world,'viewmode lit')
            for name,p,r in [('SaltSea',[-496877,1035200,29000],[-31,-90]),
                              ('SaltHarbour',[-484640,1004180,-650],[-20,-34]),
                              ('SaltPoint',[-512045,1002765,-2030],[-13,-146])]:
                ws.set_level_viewport_camera_info(u.Vector(*p),u.Rotator(pitch=r[0],yaw=r[1]))
                start=time.monotonic()
                while time.monotonic()-start<5:yield
                u.SystemLibrary.execute_console_command(world,'HighResShot 1 filename='+(src/(name+'.png')).as_posix())
                while time.monotonic()-start<7:yield
        finally:ws.set_level_viewport_camera_info(loc,rot)
    if mode=='oceancheck':
        from collections import Counter
        before=dirty()
        rows=[a for a in actors.get_all_level_actors() if a.get_package().get_path_name() in before]
        print('OCEAN_STATUS modified',len(before),Counter(a.get_class().get_name() for a in rows))
        cur=current({key,'Sea'})
        verify(cur[key])
        print('OCEAN_STATUS volume',cur[key].get_package().get_path_name(),cur['Sea'].static_mesh_component.static_mesh.get_name())
        yield
    if mode=='oceanplay':
        before=dirty()
        t=SeaTrial()
        while not t.done:yield
        print('OCEAN_TEST done',len(dirty()-before))
    if mode=='oceanapply':
        sel=actors.get_selected_level_actors()
        try:apply_ocean()
        finally:actors.set_selected_level_actors(sel)
        yield
    if mode=='oceanfloor':
        # Landscape height reads can dirty streaming proxies in UE 5.8.
        # Export on a clean editor map and reload only these unmodified proxies.
        assert not dirty()
        sea_dir.mkdir(exist_ok=True)
        proxies={a.get_package().get_path_name() for a in actors.get_all_level_actors() if isinstance(a,u.LandscapeStreamingProxy)}
        dims={'Landscape':(61,55),'Landscape_Isles':(6,4)}
        for a in u.GameplayStatics.get_all_actors_of_class(world,u.Landscape):
            name=a.get_actor_label()
            print('OCEAN_CUT exporting',name)
            assert u.HoeWorldBuilderLibrary.export_sea_floor(a,*dims.pop(name))
        assert not dims
        if dirty():
            assert dirty().issubset(proxies)
            ws=test_et20.ws
            loc,rot=ws.get_level_viewport_camera_info()
            assert editor.load_level('/Game/HOE/Maps/Province_West')
            for _ in range(45):yield
            ws.set_level_viewport_camera_info(loc,rot)
        print('OCEAN_CUT raw ready',dirty())
