group('99 Studio')
floor=box('Studio ground',(0,0,-.045),(160,160,.08),'floor',0)
sc.world=b.data.worlds.new('Studio');sc.world.color=(.64,.7,.8);sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.68,.74,.85,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.55
def aim(o,t):o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
for i,(c,power,size,color) in enumerate([((-3,-4,6),750,4,(1,.84,.69)),((2,3,5),1100,3,(.8,.89,1)),((4,-2,3),340,2,(1,.84,.68)),((-5,2,2),220,2,(1,1,1))]):
 d=b.data.lights.new('Softbox','AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
 o=b.data.objects.new('Softbox',d);col.objects.link(o);o.location=c;aim(o,(0,0,1.1))
