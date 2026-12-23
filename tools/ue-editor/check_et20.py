"""Actual moving-car collision proxies, deck heights, doors, usable services."""
import unreal as u
import math
from et20_roles import roles
parts=['SM_ET20_Arc_'+r+'_Hull' for r in roles+['Tender','HL01']]
def checks(world,cars,hero,allof):
    def each(car,name):
        return [c for c in car.get_components_by_class(u.StaticMeshComponent) if c.static_mesh and c.static_mesh.get_name()=='SM_ET20_'+name]
    def trace(a,b,capsule):
        args=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[hero],u.DrawDebugTrace.NONE,False]
        hit=u.SystemLibrary.capsule_trace_single(world,a,b,radius,half,*args) if capsule else u.SystemLibrary.line_trace_single(world,a,b,*args)
        if isinstance(hit,tuple):hit=hit[1]
        if not hit:return None
        row=hit.to_tuple()
        obj=next((x for x in row if isinstance(x,u.PrimitiveComponent)),None)
        return obj.get_name() if obj else None
    capsule=hero.get_component_by_class(u.CapsuleComponent)
    radius,half=capsule.get_scaled_capsule_size()
    total=0
    failed=[]
    print('ET20_CAPSULE',radius,half)
    for i,car in enumerate(cars):
        assert each(car,parts[i][8:]),(i,parts[i])
        gear='Main' if i==19 else 'Tender' if i==18 else 'Coach'
        assert each(car,gear+'Grille')[0].is_visible()
        assert each(car,gear+'Grille_Walk')[0].get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
        def at(x,y,z):
            return car.get_actor_transform().transform_location(u.Vector(x,y,z))
        def walk(label,path):
            nonlocal total
            for a,b in zip(path,path[1:]):
                start,end=[at(x,y,z+half+21) for x,y,z in (a,b)]
                hit=trace(start,end,True)
                if hit:failed.append([i,label,a,b,hit])
                total+=1
        for sign in (-1,1):
            x=1490*sign if i==19 else -1190 if sign<0 and i==18 else 1800*sign
            r,h,run=(377,180,199) if i==19 else (190,169,135)
            walk('shaft',[(x-r-run,0,110),(x-r,0,h),(x+r,0,h),(x+r+run,0,110)])
            if not trace(at(x,0,h+25),at(x,0,h-19),False):failed.append([i,'no grille floor'])
            total+=1
        walk('technical',[(-708,0,110),(870 if i==19 else 1080,0,110)])
        walk('first',[(-1140,297,264),(-151,297,790),(-50,297,790)])
        if i==19:
            walk('pilot',[(-1302,-543,790),(-26,-543,1450),(118,-543,1450),(118,-84,1450)])
        elif i in (14,16):
            walk('cabins',[(129,-516,790),(1009,-516,1290),(1130,-516,1290),(1130,0,1290)])
        elif i not in (6,7,13,18):
            walk('second',[(147,-540,790),(200,-540,790),(1200,-540,1300),(1325,-540,1300)])
        if i in (0,12):
            climb=[(1431+118*math.cos(-math.pi/2+j*math.pi/16),635+118*math.sin(-math.pi/2+j*math.pi/16),1300+864*j/64) for j in range(65)]
            walk('spiral',[(1280,517,1300)]+climb+[(1580,517,2164),(2180,517,2164)])
        if i!=17:
            behind=cars[0 if i==18 else 18 if i==19 else i+1]
            start=at(-2196,0,108+half+21)
            end=behind.get_actor_transform().transform_location(u.Vector(2196,0,108+half+21))
            hit=trace(start,end,True)
            if hit:failed.append([i,'gangway',hit])
            center=(start+end)*.5
            if not trace(center,center-u.Vector(0,0,half+42),False):failed.append([i,'missing bridge deck'])
            total+=2
        if i==18:
            for d in (-1,1):
                hit=trace(at(-1980,d*1090,250),at(-1980,d*761,250),False)
                if hit!='Interior':failed.append([i,'tender side',d,hit])
                total+=1
    result={}
    for k,i in [('HoeTrainMap',0),('HoeContractBoard',0),('HoeAuctionKiosk',8),('HoeTelegraphPost',4),('HoeDriverSeat',19),('HoeTavernCounter',6),('HoeInfirmaryTable',10),('HoeSickbed',10),('HoeCraftingBench',2),('HoeCompartmentRack',14),('HoeGuildPlatformAnvil',3),('HoeCampaignChronicleBoard',13)]:
        obj=next(a for a in allof(u.load_class(None,'/Script/HOE.'+k)) if a.get_attach_parent_actor()==cars[i])
        result[k]=i
    print('ET20_WALK',total,len(failed),failed[:8],result)
    return dict(checks=total,collisions=failed,services=result,capsule=[radius,half])
