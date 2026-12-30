'''Keep both authored closed routes unobstructed; insert a third measured turnout and independent dead-end wagon siding in the southern oval.'''
import unreal as u,math
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and 'Forgebox_NarrowRailPlayTest' in w.get_path_name() and not level.is_in_play_in_editor()
find=lambda label:next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label)
net=find('Forgebox_Integrated_Network');table=find('Forgebox_Integrated_Table');old=find('Forgebox_Play_LoopMain');layers=list(G(old,'spline_layers'))
oldpark=[a for a in sub.get_all_level_actors() if a.get_actor_label().startswith('Forgebox_Play_Parked_')];assert len(oldpark)==6
ok=lambda r:(r[0]=='' or r[0] is True) if isinstance(r,tuple) else(r is True or r=='')
cls=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor')
def segment(sid):return next(s for s in G(G(net,'graph'),'segments') if str(G(s,'id'))==str(sid))
def sample(s,first):
    a=G(s,'samples')[0 if first else -1];return G(a,'position')-V(0,0,15.5),u.MathLibrary.get_forward_vector(G(a,'rotation'))
orig=segment('Forgebox_Play_LoopMain');a,ad=sample(orig,True);b,bd=sample(orig,False)
class Curve:
    def __init__(self,pos,dir):self.pts=[pos];self.dirs=[dir];self.mags=[]
    def line(self,pos,dir=None):
        d=u.MathLibrary.vector_distance(self.pts[-1],pos);assert d>1
        self.mags.append(d);self.pts.append(pos);self.dirs.append(dir if dir else self.dirs[-1])
    def arc(self,cx,cy,r,start,end):
        sign=1 if end>start else -1;count=math.ceil(abs(end-start)/30.);t=math.radians(start)
        assert u.MathLibrary.vector_distance(V(cx+r*math.cos(t),cy+r*math.sin(t),0),self.pts[-1])<.1
        for i in range(1,count+1):
            t=math.radians(start+(end-start)*i/count);d=math.radians(abs(end-start)/count)
            self.pts.append(V(cx+r*math.cos(t),cy+r*math.sin(t),0));self.dirs.append(V(-sign*math.sin(t),sign*math.cos(t),0));self.mags.append(4*r*math.tan(d/4))
    def apply(self,actor):
        spl=G(actor,'path_spline');spl.clear_spline_points(False)
        for i,pt in enumerate(self.pts):spl.add_spline_point(pt,u.SplineCoordinateSpace.WORLD,False);spl.set_spline_point_type(i,u.SplinePointType.CURVE_CUSTOM_TANGENT,False)
        for i,dr in enumerate(self.dirs):
            spl.set_tangents_at_spline_point(i,dr*self.mags[max(0,i-1)],dr*self.mags[min(i,len(self.mags)-1)],u.SplineCoordinateSpace.WORLD,False)
        spl.update_spline();return spl

def append(label,c):
    actor=sub.spawn_actor_from_class(cls,c.pts[0]);assert actor;actor.set_actor_label(label);actor.set_folder_path('Forgebox_PlayTest');S(actor,'route_id',label);S(actor,'family',u.HOEWorldSplineFamily.NARROW_GAUGE);S(actor,'rail_head_offset_cm',15.5);S(actor,'spline_layers',layers);S(actor,'enforce_rail_geometry',True)
    sp=c.apply(actor);vr=actor.validate_narrow_gauge();assert vr and vr[0]=='',vr
    actor.rebuild_spline();assert G(actor,'generated_pieces')>0
    r=net.append_open_spline(actor,25.);assert ok(r),(label,r);print('HOE SIDING APPEND',label,sp.get_spline_length(),vr)
    return actor
with u.ScopedEditorTransaction('Clear loops and install a separate station wagon siding'):
    graph=G(net,'graph');ss=[s for s in G(graph,'segments') if str(G(s,'id'))!='Forgebox_Play_LoopMain'];assert len(ss)==15;S(graph,'segments',ss);net.modify();S(net,'graph',graph);assert ok(net.validate_graph())
    c=Curve(a,ad);c.arc(a.x,-3400,3400,90,-90);c.line(V(2000,-6800,0),V(-1,0,0));append('Forgebox_Play_LoopMainEast',c)
    anchor=sub.spawn_actor_from_class(u.TargetPoint,V(-2000,-6800,0),u.Rotator(yaw=180));anchor.set_actor_label('Forgebox_Play_SidingTurnoutAnchor')
    rs=u.HOEForgeboxRailAuthoring.attach_new_rail_assembly(net,anchor,False);assert rs,rs
    sw=next(x for x in sub.get_all_level_actors() if x.get_class().get_name()=='HOERailTurnoutVisual' and x.get_actor_label() not in ('Forgebox_Play_WestTurnout','Forgebox_Integrated_Turnout'));sw.set_actor_label('Forgebox_Play_SidingTurnout')
    straight,sd=sample(segment(G(sw,'straight_branch')),False);assert abs(straight.y+6800)<1 and sd.x<-.999,(straight,sd)
    c=Curve(straight,sd);c.line(V(b.x,-6800,0),V(-1,0,0));c.arc(b.x,-3400,3400,-90,-270);assert u.MathLibrary.vector_distance(c.pts[-1],b)<.1;append('Forgebox_Play_LoopMainWest',c)
    diverge,dd=sample(segment(G(sw,'diverging_branch')),False)
    c=Curve(diverge,dd);c.line(diverge+dd*5500.,dd);sid=append('Forgebox_Play_StationSiding',c)
    assert ok(net.validate_graph()) and ok(table.validate_binding());print('HOE SIDING GRAPH',len(G(G(net,'graph'),'segments')),len(G(G(net,'graph'),'junctions')),len(G(G(net,'graph'),'gates')))
    for car in oldpark:assert sub.destroy_actor(car)
    # Nose points toward turnout, coupled by a locomotive backing into the siding. Cars do not occupy either loop.
    offset=1250.;kinds=[(u.HOEForgeboxWagonKind.ORE,146.8,'Ore'),(u.HOEForgeboxWagonKind.WATER,162.3,'Water'),(u.HOEForgeboxWagonKind.ORE,146.8,'Ore'),(u.HOEForgeboxWagonKind.TIMBER,242.1,'Timber'),(u.HOEForgeboxWagonKind.FREIGHT,181.8,'Freight'),(u.HOEForgeboxWagonKind.PASSENGER,154.7,'Passenger')]
    for i,(kind,pin,name) in enumerate(kinds,1):
        center=offset+pin;cursor=u.HOERailCursor();S(cursor,'segment_id','Forgebox_Play_StationSiding');S(cursor,'distance_cm',center);S(cursor,'forward',False)
        r=u.HOEForgeboxRailAuthoring.create_parked_wagon(net,cursor,kind);car=r[0] if isinstance(r,tuple) else r;assert car,(i,r);car.set_actor_label(f'Forgebox_Play_Parked_{i:02d}_{name}');print('HOE SIDING PARKED',i,center,car.get_actor_location());offset=center+pin+30
    assert sub.destroy_actor(old)
    assert level.save_current_level()
print('HOE SIDING MAP SAVED',len(sub.get_all_level_actors()))
sub.set_selected_level_actors([]);aim=V(-3000,0,0);cam=V(-3000,-3500,56000);u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));assert level.save_current_level()
