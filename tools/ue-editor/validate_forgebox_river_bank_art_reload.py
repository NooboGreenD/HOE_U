"""Read-only verification of the optional artist-dressed map after a separate save/reload."""
import unreal as u,math,hashlib,array,collections
G=lambda a,p:a.get_editor_property(p);ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_RiverLandscapeBankArtTest" in w.get_path_name() and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();land=next(a for a in actors if a.get_actor_label()=="Forgebox_Lookdev_SyntheticLandscape")
assert G(land,"landscape_material").get_name()=="M_RiverBankArt_LandscapeBlend"
coords=[u.Vector2D(-6300.+i*50.,-3150.+j*50.) for j in range(127) for i in range(253)]
heights=list(u.HoeWorldBuilderLibrary.sample_saved_landscape(land,coords));assert len(heights)==32131 and all(math.isfinite(z) for z in heights)
sha=hashlib.sha256(array.array("f",heights).tobytes()).hexdigest();assert sha=="d28551baa86ed9543665aa2819468bfc1e05267ff86b0fa622c5364799090126"
for name,hits in (("Calm",471),("Torrent",507)):
    a=next(a for a in actors if a.get_actor_label()=="Forgebox_Lookdev_"+name);assert G(a,"last_build_valid")
    assert G(a,"water_mesh").get_num_sections()==3 and G(a,"channel_mesh").get_num_sections()==5
    assert G(a,"water_material").get_name()=="M_RiverLookdev_Water"
    assert G(a,"bank_material").get_name()=="M_RiverBankArt_BankBlend" and G(a,"wet_bank_material").get_name()=="M_RiverBankArt_WetBankBlend" and G(a,"bed_material").get_name()=="M_RiverBankArt_BedBlend"
    q=a.survey_river_terrain(10000.);assert G(q,"valid") and G(q,"landscape_hits")==hits and G(q,"missing_samples")==0
    print("HOE RIVER BANK ART RELOAD SURVEY",name,G(q,"status"))
counts=collections.Counter();veg=0
for a in actors:
    label=a.get_actor_label()
    if not label.startswith("Forgebox_BankArt_"):continue
    c=a.get_component_by_class(u.StaticMeshComponent);assert c and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    m=G(c,"static_mesh");assert m
    if label.startswith("Forgebox_BankArt_Veg_"):veg+=1;assert m.get_name().startswith("SM_Ashwood_")
    else:counts[m.get_name()]+=1;assert m.get_name().startswith("SM_RiverBankArt_")
assert sum(counts.values())==193 and len(counts)==6 and veg==194,(counts,veg)
print("HOE RIVER BANK ART RELOAD PASS",sum(counts.values()),veg,dict(counts),"all no collision, same Landscape SHA",sha,"no rebuild/save")
