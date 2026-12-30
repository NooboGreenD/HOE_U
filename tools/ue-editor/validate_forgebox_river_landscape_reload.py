"""Read-only proof of persisted river geometry and real Landscape survey after editor reload."""
import unreal as u, math, hashlib,array
V=u.Vector;V2=u.Vector2D;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and "Forgebox_RiverLandscapeLookdevTest" in w.get_path_name() and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();land=next(a for a in actors if a.get_actor_label()=="Forgebox_Lookdev_SyntheticLandscape")
assert isinstance(land,u.LandscapeProxy)
coords=[V2(-6300.+i*50.,-3150.+j*50.) for j in range(127) for i in range(253)]
heights=list(u.HoeWorldBuilderLibrary.sample_saved_landscape(land,coords));assert len(heights)==32131 and all(math.isfinite(z) for z in heights)
print("HOE RIVER RELOAD LANDSCAPE SHA",hashlib.sha256(array.array("f",heights).tobytes()).hexdigest())
for name in ("Calm","Torrent"):
    a=next(a for a in actors if a.get_actor_label()=="Forgebox_Lookdev_"+name)
    assert G(a,"last_build_valid")
    wa=G(a,"water_mesh");ch=G(a,"channel_mesh");assert wa.get_num_sections()==3 and ch.get_num_sections()==5
    assert [wa.get_material(i).get_name() for i in range(3)]==["M_RiverLookdev_"+s for s in ("Water","Shallow","Shallow")]
    assert [ch.get_material(i).get_name() for i in range(5)]==["M_RiverLookdev_"+s for s in ("Bed","WetBank","WetBank","Bank","Bank")]
    assert wa.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION and ch.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
    q=a.survey_river_terrain(10000.);assert G(q,"valid") and G(q,"missing_samples")==0
    rows=G(q,"stations");assert G(q,"landscape_hits")==3*len(rows) and all(G(r,"landscape_mask")==7 for r in rows)
    print("HOE RIVER RELOAD PASS",name,"3/5 sections and materials, landscape hits",G(q,"landscape_hits"),"stations",len(rows))
print("HOE RIVER RELOAD ALL PASS: no rebuild or save invoked")
