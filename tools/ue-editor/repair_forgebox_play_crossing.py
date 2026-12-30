'''Repair only the south connector on the separate PLAY map; no unintended at-grade crossing.''' 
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
# R-L-R tangent continuous path, radius 16.1 m; choose southern middle circle to avoid the Port1 approach crossing.
def connector(a,ad,b,bd):
    r=1610.;ta=math.atan2(ad.y,ad.x);tb=math.atan2(bd.y,bd.x)
    right=lambda t:V(math.sin(t),-math.cos(t),0)
    c1=a+right(ta)*r;c3=b+right(tb)*r;delta=c3-c1;dist=math.hypot(delta.x,delta.y);assert dist<4*r
    normal=V(-delta.y/dist,delta.x/dist,0);mid=(c1+c3)*.5;h=math.sqrt((2*r)**2-(dist*.5)**2)
    c2=min((mid+normal*h,mid-normal*h),key=lambda p:p.y)
    p1=(c1+c2)*.5;p2=(c2+c3)*.5
    v1=(c1-p1)/r;v2=(c3-p2)/r
    t1=math.atan2(v1.x,-v1.y);t2=math.atan2(v2.x,-v2.y)
    d0=math.degrees(ta);d1=math.degrees(t1);d2=math.degrees(t2);d3=math.degrees(tb)
    while d1>d0:d1-=360
    while d2<d1:d2+=360
    while d3>d2:d3-=360
    c=Curve(a,ad);c.arc(c1.x,c1.y,r,d0+90,d1+90);c.arc(c2.x,c2.y,r,d1-90,d2-90);c.arc(c3.x,c3.y,r,d2+90,d3+90)
    return c
with u.ScopedEditorTransaction('Avoid unintended at-grade crossing at south turntable approach'):
    rebuild('Forgebox_Play_SouthConnector',connector)
    ss=next(s for s in segments if str(G(s,'id'))=='Forgebox_Play_SouthConnector');pts=[G(p,'position') for p in G(ss,'samples')];a=pts[0];b=pts[-1]
    buckets={}
    for seg in segments:
        if seg==ss or str(G(seg,'id'))=='Forgebox_Play_SouthConnector':continue
        for m in list(G(seg,'samples'))[::3]:
            v=G(m,'position')
            if u.MathLibrary.vector_distance(v,a)<300 or u.MathLibrary.vector_distance(v,b)<300:continue
            buckets.setdefault((math.floor(v.x/300),math.floor(v.y/300)),[]).append(v)
    closest=1.e10
    for p in pts[::2]:
        if u.MathLibrary.vector_distance(p,a)<300 or u.MathLibrary.vector_distance(p,b)<300:continue
        x=math.floor(p.x/300);y=math.floor(p.y/300)
        for dx in (-2,-1,0,1,2):
            for dy in (-2,-1,0,1,2):
                for q in buckets.get((x+dx,y+dy),[]):closest=min(closest,u.MathLibrary.vector_distance(p,q))
    assert closest>=160.,closest
    net.modify();S(graph,'segments',segments);S(net,'graph',graph);assert ok(net.validate_graph()) and ok(table.validate_binding());v=find('Forgebox_Play_SouthConnector').validate_narrow_gauge();assert ok(v),v
    print('HOE NO-CROSSING CONNECTOR PASS',v,'min clearance cm',closest,'length m',G(pts[-1],'x') if False else G(G(ss,'samples')[-1],'distance_cm')/100.)
    assert level.save_current_level()
# Refresh exact schematic data after the verified geometry change.
import json
allactors=sub.get_all_level_actors();xyz=lambda v:[v.x/100,v.y/100,v.z/100]
objects=[{'label':a.get_actor_label(),'position':xyz(a.get_actor_location())} for a in allactors if a.get_class().get_name() in ('HOERailTurnoutVisual','HOERailTurntablePrototype','HOERailVehiclePrototype','HOERailWagonPrototype')]
road=find('Forgebox_Play_Road');rsp=G(road,'path_spline');roads=[xyz(rsp.get_location_at_distance_along_spline(rsp.get_spline_length()*i/100,u.SplineCoordinateSpace.WORLD)) for i in range(101)]
ss=[{'id':str(G(a,'id')),'start':str(G(a,'start_node')),'end':str(G(a,'end_node')),'points':[xyz(G(p,'position')) for p in G(a,'samples')]} for a in segments]
Path(r'E:\HOE_5\HOE_U\HOE\Saved\Logs\Forgebox_26_PlayGraph_20261229.json').write_text(json.dumps({'segments':ss,'objects':objects,'road':roads},ensure_ascii=False),encoding='utf-8')
print('HOE NO-CROSSING MAP SAVED',len(sub.get_all_level_actors()))