'''New standard-family actual rolling stock via real native Forgebox authoring API.'''
import unreal as u,json,hashlib,math
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
eal=u.EditorAssetLibrary
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
source='/Game/HOE/Maps/Forgebox_StandardRailTest';dest='/Game/HOE/Maps/Forgebox_StandardSteamPlayTest'
assert source in ue.get_editor_world().get_path_name() and not level.is_in_play_in_editor()
retry=eal.does_asset_exist(dest)
report=json.loads(Path(r'E:\HOE_5\HOE_U\HOE\Saved\Logs\Forgebox_27_StandardArtImport.json').read_text())
families=report['families'];ys=report['y_sign'];assert ys in (-1,1)
base='/Game/HOE/Art/Transportation/Forgebox/StandardRail'
root=Path(r'E:\HOE_5\HOE_U\HOE\Content')
protected=[root/'HOE/Maps/Forgebox_NarrowRailPlayTest.umap',root/'HOE/Maps/Forgebox_StandardRailTest.umap',root/'HOE/Art/Kit/Meshes/SM_Kit_Locomotive.uasset']
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
proxy=base+'/SM_Standard_LegacyLoco_Proxy'
if not eal.does_asset_exist(proxy):assert eal.duplicate_asset('/Game/HOE/Art/Kit/Meshes/SM_Kit_Locomotive',proxy)
pm=u.load_asset(proxy);assert pm and eal.save_loaded_asset(pm,False)
assert (root/'HOE/Art/Transportation/Forgebox/StandardRail/SM_Standard_LegacyLoco_Proxy.uasset').is_file()
# Keep the spline-deforming rail and exact cab-query shell on their real triangle geometry,
# not a simplified Nanite fallback. Only new standard assets are touched.
smes=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
for rel in ('StandardTrack/SM_StdTrack_Rail4m','StandardTrack/SM_StdTrack_Sleeper65','StandardTrack/SM_StdTrack_FastenerSingle','Locomotive_232/SM_StdLoco_232_Body'):
    q=u.load_asset(base+'/Meshes/'+rel);assert q,rel
    ns=smes.get_nanite_settings(q)
    if G(ns,'enabled'):
        S(ns,'enabled',False);smes.set_nanite_settings(q,ns,True);assert eal.save_loaded_asset(q,False)
    assert not G(smes.get_nanite_settings(q),'enabled'),rel
    print('HOE STANDARD NON-NANITE exact rail/cab mesh',rel)
if retry:assert level.load_level(dest)
else:assert level.new_level_from_template(dest,source)
w=ue.get_editor_world();assert dest in w.get_path_name()
assert not any(a.get_actor_label().startswith(('HOE_StandardSteam','HOE_Standard_')) for a in sub.get_all_level_actors()),'Existing changed play fixture; refuse overwrite'
def find(label):return next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label)
def value(r):return r[0] if isinstance(r,tuple) else r
def good(r):return bool(value(r))
def traced(track,x,y):
    actors=sub.get_all_level_actors()
    hit=u.SystemLibrary.line_trace_single(w,V(x,y,100),V(x,y,-20),u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[a for a in actors if a!=track],u.DrawDebugTrace.NONE,True)
    if isinstance(hit,tuple):hit=hit[1]
    d=hit.to_tuple() if hit else None
    if d and d[0]:return d[5].z
    return -100.
with u.ScopedEditorTransaction('Forgebox standard steam rolling stock test'):
    net=find('Standard_Network');old=find('Standard_Legacy_Proxy');assert G(net,'standard_gauge') and G(old,'standard_gauge_vehicle')
    origin=G(old,'initial_cursor');assert G(origin,'distance_cm')==18000.
    # Same exact route geometry with production-shaped assets, not rescaled R479.
    for n in ('Standard_Straight','Standard_Curve'):
        tr=find(n);tr.configure_standard_rail_preset()
        ls=G(tr,'spline_layers');assert len(ls)==5 and all('StdTrack' in G(x,'mesh').get_name() for x in ls)
        assert G(tr,'generated_pieces')>0
        print('HOE STANDARD ART TRACK',n,G(tr,'generated_pieces'),[str(G(x,'layer_role')) for x in ls])
    straight=find('Standard_Straight')
    tr_rail=straight.get_components_by_class(u.SplineMeshComponent)
    assert len(tr_rail)==200
    assert sorted({round(c.get_start_position().y,3) for c in tr_rail})==[-75.25,75.25]
    # Actual complex-collision vertical trace from above, verifying head surface not just bounds.
    for side in (-1,1):
        for y in (75.25,72.,78.5):
            z=traced(straight,-21000,11000+side*y)
            assert abs(z-28.)<.25,(side,y,z)
        gapz=traced(straight,-21000,11000+side*71.5)
        assert gapz<27.5,(side,gapz)
    print('HOE STANDARD ART RAILHEAD CONTACT PASS both heads 28cm, 143.5cm inner gauge')
    # One explicit family rejection across genuine R479 network.
    narrow=find('Forgebox_Integrated_Network')
    assert not good(u.HOEForgeboxStandardRailAuthoring.create_locomotive(narrow,origin))
    assert not good(u.HOEForgeboxRailAuthoring.create_locomotive(net,origin))
    assert sub.destroy_actor(old)
    a=u.HOEForgeboxStandardRailAuthoring.create_locomotive(net,origin)
    lead=value(a);assert lead,a
    assert lead.validate_standard_rig()
    lead.set_actor_label('Standard_Steam_232')
    cars=[]
    for f in [n for n in families if n!='Locomotive_232']:
        a=u.HOEForgeboxStandardRailAuthoring.append_wagon(lead,f)
        car=value(a);assert car,a
        assert car.validate_standard_rig();car.set_actor_label('Standard_Car_'+f)
        cars.append(car)
        print('HOE STANDARD CAR AUTHORING',f,'pin',G(car,'front_link_pivot'),G(car,'rear_link_pivot'),'kingpins',G(car,'front_axle_pivot'),G(car,'rear_axle_pivot'),'parts',len(G(car,'standard_parts')))
    assert len(G(lead,'consist_wagons'))==7
    # Extra independent repeat type (a second gondola), parked far behind current consist.
    c=u.HOERailCursor();S(c,'segment_id','Standard_Straight');S(c,'forward',True);S(c,'distance_cm',3000.)
    a=u.HOEForgeboxStandardRailAuthoring.create_parked_wagon(net,c,'Gondola');parked=value(a);assert parked,a
    parked.set_actor_label('Standard_Parked_Gondola_Repeat')
    print('HOE STANDARD REPEAT PARKED',parked.get_actor_location())
    # Duplicate on occupied position must be rejected before creating any actor.
    count=len(sub.get_all_level_actors());assert not good(u.HOEForgeboxStandardRailAuthoring.create_parked_wagon(net,c,'Gondola'))
    assert len(sub.get_all_level_actors())==count
    entry=lead.get_driver_entry_world();start=find('Forgebox_Play_Start')
    # Keep the actual driver/coupling walking side level and unobstructed; opposite side retains station platform.
    if ys<0:
        platform=find('Standard_Platform');q=platform.get_actor_location()
        platform.set_actor_location(V(q.x,10550,q.z),False,True)
    start.set_actor_location(V(entry.x,entry.y-ys*55,180.),False,True)
    start.set_actor_rotation(u.Rotator(yaw=90.*ys),False)
    cam=V(-9500,5800,5500);aim=V(-4300,11000,150)
    u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
    sub.set_selected_level_actors([lead])
    assert level.save_current_level()
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in before.items())
print('HOE STANDARD PLAY MAP PASS',w.get_path_name(),'cars',len(cars),'one independent repeat; protected maps/source unchanged')
