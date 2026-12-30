"""UE 5.8 · call install(g) on the clean base CrownLand graph and save only that asset after review."""
from math import *
import unreal as u
TITLE='C1 H05 Meadow 000 001 porters'
def install(g,boxes):
    assert g.get_name()=='PCG_W04_CrownLand'
    nodes=list(g.get_editor_property('nodes'))
    assert len(nodes)==129 and all(str(x.get_editor_property('node_title'))!=TITLE for x in nodes)
    land,=[x for x in nodes if str(x.get_editor_property('node_title'))=='W06 verges Meadow' and x.get_settings().get_class().get_name()=='PCGDifferenceSettings']
    pts=[]
    for i,(tag,x,y,z,yaw,w,d)in enumerate(boxes):
        p=u.PCGPoint()
        p.bounds_min=u.Vector(-100*w,-100*d,-550)
        p.bounds_max=u.Vector(100*w,100*d,550)
        p.transform=u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(yaw=yaw))
        p.seed=1050501+i;p.steepness=1.;p.density=1.
        pts.append(p)
    g.modify()
    n,st=g.add_node_of_type(u.PCGCreatePointsSettings)
    n.set_node_position(-385,-1850);n.set_editor_property('node_title',TITLE)
    st.set_editor_property('coordinate_space',u.PCGCoordinateSpace.WORLD)
    st.set_editor_property('cull_points_outside_volume',False)
    st.set_editor_property('points_to_create',pts)
    assert g.add_edge(n,'Out',land,'Differences')
    assert len(g.get_editor_property('nodes'))==130
    g.force_notification_for_editor()

