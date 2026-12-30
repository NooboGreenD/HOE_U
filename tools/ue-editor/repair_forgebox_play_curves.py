'''Replace only three new sandbox paths with tangent-continuous arcs; retain graph IDs and gates.'''
import unreal as u,math
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and 'Forgebox_NarrowRailPlayTest' in w.get_path_name() and not level.is_in_play_in_editor()
find=lambda label:next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label)
net=find('Forgebox_Integrated_Network');table=find('Forgebox_Integrated_Table');graph=G(net,'graph');segments=list(G(graph,'segments'))
ok=lambda r:r[0] if isinstance(r,tuple) else(r is True or r=='')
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
    assert minradius>=700,(label,minradius)
    S(s,'samples',samples);segments[i]=s
    print('HOE PLAY SMOOTH',label,'length m',length/100.,'minimum radius m',minradius/100.,'pieces',G(a,'generated_pieces'))
def main(a,ad,b,bd):
    c=Curve(a,ad);c.arc(a.x,-3400,3400,90,-90);c.line(V(b.x,-6800,0),V(-1,0,0));c.arc(b.x,-3400,3400,-90,-270)
    return c
def connector(a,ad,b,bd):
    theta=math.atan2(ad.y,ad.x);r=1000.;cx=a.x+r*math.sin(theta);cy=a.y-r*math.cos(theta)
    c=Curve(a,ad);c.arc(cx,cy,r,math.degrees(theta)+90.,0.)
    x=c.pts[-1].x;r2=(b.x-x)/2.;assert r2>=700
    c.line(V(x,-4100,0),V(0,-1,0));c.arc(x+r2,-4100,r2,180,360);c.line(b,bd)
    return c
def north(a,ad,b,bd):
    c=Curve(a,ad);c.arc(a.x-3200,a.y,3200,0,90)
    c.line(V(-19000,5700,0),V(-1,0,0));c.arc(-19000,3450,2250,90,270);c.line(b,bd)
    return c
with u.ScopedEditorTransaction('Smooth closed routes of Forgebox play sandbox only'):
    rebuild('Forgebox_Play_LoopMain',main);rebuild('Forgebox_Play_SouthConnector',connector);rebuild('Forgebox_Play_LoopBranch',north)
    net.modify();S(graph,'segments',segments);S(net,'graph',graph)
    assert ok(net.validate_graph()) and ok(table.validate_binding()),net.validate_graph()
    assert len(G(G(net,'graph'),'segments'))==16 and len(G(G(net,'graph'),'junctions'))==2 and len(G(G(net,'graph'),'gates'))==4
assert level.save_current_level()
print('HOE PLAY SMOOTH GRAPH PASS')
# Import approved separated UI components with unique names in existing cooked Art/UI.
src=Path(r'E:\HOE_5\HOE_U\tools\art\forgebox\rail_ui\UMG');dest='/Game/HOE/Art/UI';tools=u.AssetToolsHelpers.get_asset_tools()
for png in sorted(src.glob('*.png')):
    name='T_UI_Rail_'+png.stem
    if not u.EditorAssetLibrary.does_asset_exist(dest+'/'+name):
        task=u.AssetImportTask();S(task,'filename',str(png));S(task,'destination_path',dest);S(task,'destination_name',name);S(task,'automated',True);S(task,'replace_existing',False);S(task,'save',False)
        tools.import_asset_tasks([task]);assert u.EditorAssetLibrary.does_asset_exist(dest+'/'+name),name
    tex=u.load_asset(dest+'/'+name);assert tex
    S(tex,'compression_settings',u.TextureCompressionSettings.TC_EDITOR_ICON)
    S(tex,'lod_group',u.TextureGroup.TEXTUREGROUP_UI)
    S(tex,'mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    assert u.EditorAssetLibrary.save_loaded_asset(tex)
print('HOE PLAY UI IMPORT PASS',len(list(src.glob('*.png'))))
