"""Disposable PIE sea trials, using the same helm and collision path as gameplay."""
from ocean_pass import *

class SkiffTrial(SeaTrial):
    def probe(self,w):
        harbor,=u.GameplayStatics.get_all_actors_of_class(w,u.HoeHarbour)
        sea,=u.GameplayStatics.get_all_actors_of_class(w,u.HoeSeaVolume)
        hero=u.GameplayStatics.get_player_character(w,0)
        ships=lambda:list(harbor.get_editor_property('skiffs'))
        boats=ships()
        assert len(boats)>=8
        print('SKIFF_COUNT',len(boats))
        def place(a,x,y,angle):
            a.set_actor_location_and_rotation(u.Vector(x,y,-4500),u.Rotator(yaw=angle),False,True)
        def drive(i,seconds,power,turn=0.):
            return harbor.call_method('TestSkiffRun',(i,float(seconds),float(power),float(turn)))
        def press():
            harbor.call_method('TestHelmKey',(True,));yield
            harbor.call_method('TestHelmKey',(False,));yield
            yield
        def helm():return harbor.call_method('HelmIndex')
        # A plain mesh, no tags, no reference in the authored harbour actor.
        factory=u.get_default_object(u.GameplayStatics)
        tr=u.Transform(location=u.Vector(-496877,1050000,-4500),scale=u.Vector(1.25,1.25,1.25))
        scale=u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT
        extra=factory.call_method('BeginDeferredActorSpawnFromClass',(w,u.StaticMeshActor.static_class(),tr,u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,None,scale))
        extra.static_mesh_component.set_mobility(u.ComponentMobility.MOVABLE)
        assert extra.static_mesh_component.set_static_mesh(boats[0].static_mesh_component.static_mesh)
        extra.static_mesh_component.set_mobility(u.ComponentMobility.STATIC)
        factory.call_method('FinishSpawningActor',(extra,tr,scale))
        for _ in range(3):yield
        index=ships().index(extra)
        print('SKIFF_EXTRA',index,pos(extra),extra.get_actor_scale3d())
        hero.detach_from_actor(u.DetachmentRule.KEEP_WORLD,u.DetachmentRule.KEEP_WORLD,u.DetachmentRule.KEEP_WORLD)
        hero.character_movement.stop_movement_immediately()
        hero.set_actor_location(u.Vector(-496877,1050260,-4530),False,True)
        hero.character_movement.set_movement_mode(u.MovementMode.MOVE_FALLING)
        yield
        yield from press()
        boarded=helm()==index and hero.get_attach_parent_actor()==extra
        print('SKIFF_REMOTE boarded',boarded,helm(),pos(hero))
        if boarded:
            yield from press()
            swim=hero.character_movement.is_swimming() and helm()<0
            yield from press()
            print('SKIFF_REMOTE swimming',swim,'reboarded',helm()==index)
            boarded=boarded and swim and helm()==index
            if helm()==index:yield from press()
        assert helm()<0
        # Every stern must stop on the water side of its own quay. Then leave again.
        stops=0
        for i,b in enumerate(boats[:8]):
            t=b.get_actor_transform()
            reverse=drive(i,7,-1)
            creep=drive(i,2,-1)
            out=drive(i,1,1)
            print('SKIFF_PIER',i,round(reverse,1),round(creep,1),round(out,1),pos(b))
            stops+=int(0<reverse<280 and creep<2 and out>55)
            b.set_actor_transform(t,False,True)
            yield
        # Depart from inside the old perimeter, through the mouth, then go another 600m.
        place(extra,-496877,1006500,90)
        sailed=drive(index,95,1)
        print('SKIFF_PASSAGE',round(sailed,1),pos(extra))
        yield
        coast=0
        for x,shore in [(-522000,1004366),(-474000,1004351),(-452000,997362)]:
            place(extra,x,shore+6500,-90)
            dist=drive(index,18,1)
            creep=drive(index,2,1)
            point=extra.get_actor_location()
            gap=point.y-shore
            wet=sea.contains_water(u.Vector(point.x,point.y-388,-4510))
            back=drive(index,1,-1)
            coast+=int(dist>2000 and gap>=386 and wet and creep<2 and back>55)
            print('SKIFF_COAST',x,round(dist,1),round(gap,1),wet,round(creep,1),round(back,1))
            yield
        print('SKIFF_SUMMARY',stops,coast,boarded,sailed)
        assert stops==8 and coast==3 and boarded and sailed>60000

def run(mode):
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    if mode=='skiffplay':
        trial=SkiffTrial()
        while not trial.done:yield
    elif mode.startswith('skiffport'):
        import skiff_port
        yield from importlib.reload(skiff_port).run(mode)
