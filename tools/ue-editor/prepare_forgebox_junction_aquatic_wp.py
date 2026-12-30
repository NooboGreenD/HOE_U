"""Independent WP fixture; two short clusters separated by 3km, not a 3km plant run. No terrain/support claims here (already proved in other maps)."""
import unreal as u, math
G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
V=u.Vector;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
PATH='/Game/HOE/Maps/Forgebox_JunctionAquaticWPTest';PREFIX='Forgebox_JunctionAquaticWP_'
assert not level.is_in_play_in_editor() and not u.EditorAssetLibrary.does_asset_exist(PATH)
assert level.new_level(PATH,True);w=ue.get_editor_world();assert w and PATH in w.get_path_name()
settings=next(iter(u.GameplayStatics.get_all_actors_of_class(w,u.WorldSettings)));assert G(settings,'world_partition');S(settings,'default_game_mode',u.load_class(None,'/Script/Engine.GameModeBase'))
road=u.HOEForgeboxRoadSectionAuthoring;join=u.HOEForgeboxRoadJunctionAuthoring;aqua=u.HOEForgeboxRiverAquaticAuthoring;river=u.HOEForgeboxRiverSectionAuthoring
rcls=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOERiverSplineActor')
plantBase='/Game/HOE/Art/Environment/Forgebox/RiverNaturalLookdev/AquaticPlants/Meshes/SM_RiverAquatic_';species=[u.load_asset(plantBase+x) for x in ('Ribbon','LeafClump','CoarseReeds')];assert all(species)
keys=[u.HOERoadProfileKind.COBBLED_INTERCITY,u.HOERoadProfileKind.RURAL_GRAVEL,u.HOERoadProfileKind.DIRT_CART_ROAD];mats=[u.load_asset('/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Materials/M_RoadNatural_'+x) for x in ('Cobble','Gravel','Dirt')];assert all(mats)
for cluster,x in enumerate((0.,300000.)):
    tag=PREFIX+str(cluster);center=V(x,0.,4000.);sources=[];starts=[]
    for i,angle in enumerate((0,120,240)):
        a=road.create_road_profile(keys[i],center)[0];assert a;a.set_actor_label(tag+'_RoadSource_'+str(i));S(a,'rebuild_on_construction',False)
        s=G(a,'path_spline');s.clear_spline_points(False);theta=math.radians(angle);far=V(6000*math.cos(theta),6000*math.sin(theta),0.)
        start=i%2==0;starts.append(start)
        for j,pos in enumerate((V(),far) if start else (far,V())):s.add_spline_point(pos,u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(j,u.SplinePointType.LINEAR,False)
        s.update_spline();p=G(a,'profile');S(p,'natural_surface',True);S(p,'sample_step_cm',100.);S(a,'profile',p)
        for prop in ('carriageway_material','left_shoulder_material','right_shoulder_material'):S(a,prop,mats[i])
        a.rebuild_road();assert G(a,'last_build_valid'),G(a,'generation_status');sources.append(a)
    before={a.get_name() for a in sub.get_all_level_actors()};node,status=join.build_road_junction(sources,starts,center,1000.,2500.,mats[0],False,True);assert node,status;node.set_actor_label(tag+'_Junction');assert join.validate_road_junction(node)
    outputs=[a for a in sub.get_all_level_actors() if isinstance(a,u.HOERoadSectionActor) and a.get_name() not in before];assert len(outputs)==6
    for a in outputs:a.set_actor_label(tag+'_JunctionPiece_'+str(G(a,'section_index')))
    a=sub.spawn_actor_from_class(rcls,V(x,10000.,4000.),u.Rotator());assert a;a.set_actor_label(tag+'_RiverSource');S(a,'rebuild_on_construction',False);assert a.apply_preset(u.HOERiverPreset.MOUNTAIN_TORRENT)
    p=G(a,'profile')
    for k,v in {'water_width_cm':500.,'depth_cm':100.,'bank_width_cm':150.,'bank_rise_cm':50.,'sample_step_cm':50.,'natural_bed':True,'natural_seed':1947,'natural_bank_variation':.12,'natural_bed_relief':.18,'fit_natural_bank_crests':False}.items():S(p,k,v)
    S(a,'profile',p);s=G(a,'path_spline');s.clear_spline_points(False)
    for i,xx in enumerate(range(0,10801,600)):
        t=max(0.,min(1.,(xx-3600.)/2400.));drop=.09*(min(xx,3600.)+2400.*(t-t**3+.5*t**4));grade=.09*(1.-t*t*(3.-2*t));s.add_spline_point(V(xx-5400.,0.,700.-drop),u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(i,u.SplinePointType.CURVE_CUSTOM_TANGENT,False);s.set_tangent_at_spline_point(i,V(600.,0.,-600.*grade),u.SplineCoordinateSpace.LOCAL,False)
    s.update_spline();a.rebuild_river();assert G(a,'last_build_valid'),G(a,'generation_status')
    def build_and_snapshot():
        parts,status=aqua.build_aquatic_plants(a,species,2500.,1947,.85);assert parts,status
        result=[];keys=set()
        for q in parts:
            index=G(q,'section_index');sp=G(q,'species_index');assert (index,sp) not in keys;keys.add((index,sp));assert q.validate_installed()
            for inst in G(q,'instances'):
                distance=G(inst,'distance_cm');assert index*2500.<=distance<(index+1)*2500.;result.append((q.get_name(),distance,G(inst,'speed01'),G(inst,'phase')))
        return sorted(result)
    first=build_and_snapshot();second=build_and_snapshot();assert first==second and len(first)>8
    pieces,status=river.build_river_sections(a,2500.,True);assert len(pieces)>=4,status;assert river.validate_river_sections(a)
    print('HOE JUNCTION AQUATIC WP CLUSTER PASS',cluster,len(outputs),len(first),len(pieces),'half-open ownership and exact river split')
sub.set_selected_level_actors([]);u.EditorLevelLibrary.set_level_viewport_camera_info(V(500.,1800.,5000.),u.Rotator(pitch=-15,yaw=0))
packages=list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages());assert packages and all('Forgebox_JunctionAquaticWPTest' in p.get_path_name() for p in packages)
assert u.EditorLoadingAndSavingUtils.save_packages(packages,True);print('HOE JUNCTION AQUATIC WP MAP SAVED',len(packages))
