'''Replace only three new sandbox paths with tangent-continuous arcs; retain graph IDs and gates.'''
import unreal as u,math
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and 'Forgebox_NarrowRailPlayTest' in w.get_path_name() and not level.is_in_play_in_editor()
find=lambda label:next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label)
net=find('Forgebox_Integrated_Network');table=find('Forgebox_Integrated_Table');graph=G(net,'graph');segments=list(G(graph,'segments'))
ok=lambda r:(r[0] is True or r[0]=='') if isinstance(r,tuple) else(r is True or r=='')
def endpos(s,first):
    a=G(s,'samples')[0 if first else -1];return G(a,'position')-V(0,0,15.5),u.MathLibrary.get_forward_vector(G(a,'rotation'))
def unit(a):return (math.cos(a),math.sin(a))
class Curve:
    def __init__(self,pos,dir):
        self.pts=[pos];self.dirs=[dir];self.mags=[]
    def line(self,pos,dir=None):
        d=u.MathLibrary.vector_distance(self.pts[-1],pos);assert d>1
        self.mags.append(d);self.pts.append(pos);self.dirs.append(dir if dir else self.dirs[-1])
    def arc(self,cx,cy,r,start,end):
        sign=1 if end>start else -1;count=math.ceil(abs(end-start)/30.)
        a=math.radians(start)
        x=V(cx+r*math.cos(a),cy+r*math.sin(a),0)
        assert u.MathLibrary.vector_distance(x,self.pts[-1])<.1,(x,self.pts[-1])
        for i in range(1,count+1):
            t=math.radians(start+(end-start)*i/count);d=math.radians(abs(end-start)/count)
            self.pts.append(V(cx+r*math.cos(t),cy+r*math.sin(t),0))
            self.dirs.append(V(-sign*math.sin(t),sign*math.cos(t),0))
            self.mags.append(4*r*math.tan(d/4))
    def apply(self,a):
        spl=G(a,'path_spline');spl.clear_spline_points(False)
        for i,pt in enumerate(self.pts):
            spl.add_spline_point(pt,u.SplineCoordinateSpace.WORLD,False)
            spl.set_spline_point_type(i,u.SplinePointType.CURVE_CUSTOM_TANGENT,False)
        for i,dr in enumerate(self.dirs):
            arrive=self.mags[max(0,i-1)];leave=self.mags[min(i,len(self.mags)-1)]
            spl.set_tangents_at_spline_point(i,dr*arrive,dr*leave,u.SplineCoordinateSpace.WORLD,False)
        spl.update_spline();return spl
def rebuild(label,builder):
    i=next(i for i,s in enumerate(segments) if str(G(s,'id'))==label);s=segments[i];p0,d0=endpos(s,True);p1,d1=endpos(s,False)
    c=builder(p0,d0,p1,d1)
    assert u.MathLibrary.vector_distance(c.pts[-1],p1)<.1 and sum(q*r for q,r in zip((c.dirs[0].x,c.dirs[0].y,c.dirs[0].z),(d0.x,d0.y,d0.z)))>.999 and sum(q*r for q,r in zip((c.dirs[-1].x,c.dirs[-1].y,c.dirs[-1].z),(d1.x,d1.y,d1.z)))>.999,(label,c.pts[-1],p1)
    a=find(label);a.modify();spl=c.apply(a);a.rebuild_spline()
    length=spl.get_spline_length();n=math.ceil(length/25.);samples=[];minradius=1.e10;last=None
    for j in range(n+1):
        dist=length*j/n;tf=spl.get_transform_at_distance_along_spline(dist,u.SplineCoordinateSpace.WORLD,False)
        sm=u.HOERailSample();S(sm,'distance_cm',dist);S(sm,'position',tf.translation+V(0,0,15.5));S(sm,'rotation',tf.rotation.rotator());samples.append(sm)
        dr=u.MathLibrary.get_forward_vector(tf.rotation.rotator())
        if last:
            da=math.acos(max(-1.,min(1.,dr.x*last.x+dr.y*last.y+dr.z*last.z)))
            if da>1.e-5:minradius=min(minradius,(length/n)/da)
        last=dr
    assert minradius>=1600,(label,minradius)
    S(s,'samples',samples);segments[i]=s
    print('HOE PLAY SMOOTH',label,'length m',length/100.,'minimum radius m',minradius/100.,'pieces',G(a,'generated_pieces'))
def main(a,ad,b,bd):
    c=Curve(a,ad);c.arc(a.x,-3400,3400,90,-90);c.line(V(b.x,-6800,0),V(-1,0,0));c.arc(b.x,-3400,3400,-90,-270)
    return c
def connector(a,ad,b,bd):
    # Tangent-continuous two arcs; avoid the former 8.5m hairpin and keep clear of the main loop.
    theta=math.atan2(ad.y,ad.x);r=1800.;cx=a.x+r*math.sin(theta);cy=a.y-r*math.cos(theta)
    target=math.radians(-25.)
    c=Curve(a,ad);c.arc(cx,cy,r,math.degrees(theta)+90.,math.degrees(target)+90.)
    r2=1650.;center_x=b.x+r2
    px=center_x-r2*math.sin(target)
    py=c.pts[-1].y+(px-c.pts[-1].x)*math.tan(target)
    c.line(V(px,py,0),V(math.cos(target),math.sin(target),0))
    center_y=py-r2*math.cos(target)
    c.arc(center_x,center_y,r2,math.degrees(target)+90.,-180.)
    c.line(b,bd)
    return c
def north(a,ad,b,bd):
    c=Curve(a,ad);c.arc(a.x-3200,a.y,3200,0,90)
    c.line(V(-19000,5700,0),V(-1,0,0));c.arc(-19000,3450,2250,90,270);c.line(b,bd)
    return c

with u.ScopedEditorTransaction('Widen connector and enable measured narrow-gauge validation'):
    rebuild('Forgebox_Play_SouthConnector',connector)
    net.modify();S(graph,'segments',segments);S(net,'graph',graph)
    assert ok(net.validate_graph()) and ok(table.validate_binding()),net.validate_graph()
    for name in ('Forgebox_Play_LoopMain','Forgebox_Play_LoopBranch','Forgebox_Play_SouthConnector'):
        a=find(name);S(a,'enforce_rail_geometry',True);S(a,'minimum_rail_bend_radius_cm',1600.)
        print('HOE PLAY VALIDATION',name,a.validate_narrow_gauge());assert ok(a.validate_narrow_gauge())
        a.rebuild_spline();assert G(a,'generated_pieces')>0 and 'Previous valid' not in G(a,'generation_status')
def park_series(network,lead,prefix,cursor_for_offset):
    kinds=[(u.HOEForgeboxWagonKind.ORE,146.8,'Ore'),(u.HOEForgeboxWagonKind.WATER,162.3,'Water'),
        (u.HOEForgeboxWagonKind.ORE,146.8,'Ore'),(u.HOEForgeboxWagonKind.TIMBER,242.1,'Timber'),
        (u.HOEForgeboxWagonKind.FREIGHT,181.8,'Freight'),(u.HOEForgeboxWagonKind.PASSENGER,154.7,'Passenger')]
    rear=G(lead,'rear_coupler_offset_cm');gap=G(lead,'coupler_pin_gap_cm')
    for i,(kind,pin,name) in enumerate(kinds,1):
        offset=rear+gap+pin;cursor=cursor_for_offset(offset)
        r=u.HOEForgeboxRailAuthoring.create_parked_wagon(network,cursor,kind);car=r[0] if isinstance(r,tuple) else r
        assert car,(i,offset,r);car.set_actor_label(f'{prefix}_{i:02d}_{name}')
        print('HOE PARKED AUTHOR',car.get_actor_label(),offset,car.get_actor_location())
        rear=offset+pin
    assert len(G(lead,'consist_wagons'))==0
lead=find('Forgebox_Integrated_Lead');sw2=find('Forgebox_Play_WestTurnout');stem=next(G(j,'stem') for j in G(G(net,'graph'),'junctions') if G(j,'node')==G(sw2,'junction_node'))
def at_offset(offset):
    x=lead.get_actor_location().x-offset;cursor=u.HOERailCursor()
    S(cursor,'segment_id','Forgebox_Integrated_Base' if x>=-7000 else stem)
    S(cursor,'distance_cm',x+7000 if x>=-7000 else -7000-x);S(cursor,'forward',x>=-7000)
    return cursor
with u.ScopedEditorTransaction('Place independent mixed R479 wagons on station approach'):
    park_series(net,lead,'Forgebox_Play_Parked',at_offset)
assert level.save_current_level()
print('HOE PLAY PARKED PASS',len(sub.get_all_level_actors()))
# A distinct simple map for repeatable coupling acceptance; no changes to the earlier drive test.
src='/Game/HOE/Maps/Forgebox_NarrowRailDriveTest';dst='/Game/HOE/Maps/Forgebox_NarrowRailCouplingTest'
assert not u.EditorAssetLibrary.does_asset_exist(dst) and level.new_level_from_template(dst,src)
w=ue.get_editor_world();assert dst in w.get_path_name()
lead=find('Forgebox_Driver_Lead');net=find('Forgebox_Driver_Network')
def straight_offset(offset):
    cur=u.HOERailCursor();S(cur,'segment_id','Forgebox_Driver_Line');S(cur,'distance_cm',5000.-offset);S(cur,'forward',True);return cur
with u.ScopedEditorTransaction('Independent mixed R479 coupling test'):
    park_series(net,lead,'Forgebox_Coupling_Parked',straight_offset)
assert level.save_current_level()
print('HOE COUPLING FIXTURE PASS',len(sub.get_all_level_actors()))
# The two new whistle SoundWaves are spatially attenuated; existing audio untouched.
audio='/Game/HOE/Art/Transportation/Forgebox/Audio';name='SA_R479_Whistle'
try:
    if not u.EditorAssetLibrary.does_asset_exist(audio+'/'+name):
        att=u.AssetToolsHelpers.get_asset_tools().create_asset(name,audio,u.SoundAttenuation,u.SoundAttenuationFactory())
    else:att=u.load_asset(audio+'/'+name)
    settings=G(att,'attenuation');S(settings,'attenuate',True);S(settings,'spatialize',True);S(settings,'attenuation_shape_extents',V(800,0,0));S(settings,'falloff_distance',8000.)
    S(att,'attenuation',settings);assert u.EditorAssetLibrary.save_loaded_asset(att)
    for n in ('SFX_R479_Whistle_Single','SFX_R479_Whistle_Double'):
        wave=u.load_asset(audio+'/'+n);S(wave,'attenuation_settings',att);assert u.EditorAssetLibrary.save_loaded_asset(wave)
    print('HOE WHISTLE SPATIAL ATTENUATION PASS')
except Exception as error:print('HOE WHISTLE SPATIAL ATTENUATION NOT APPLIED',repr(error))
