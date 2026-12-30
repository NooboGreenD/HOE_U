group('90 Scale checks')
with b.data.libraries.load(str(root.parent/'vein_locomotive/07/VeinLocomotive_07_rigid.blend'),link=False) as (src,dst):
 dst.collections=[n for n in src.collections if not n.startswith(('98 ','99 '))]
train=b.data.collections.new('Loco 07 reference')
for c in dst.collections:train.children.link(c)
inst=empty('Scale 4514 mm',(0,0,.155));inst.instance_type='COLLECTION';inst.instance_collection=train;inst.parent=deck
def limb(a,d,r):bar('Guide',a,d,r,'guide')
for s in [-1,1]:
 x=2.455+s*.103;y=-3.711
 box('Shoe',(x,y+.025,.053),(.105,.247,.101),'dark',.025)
 limb((x,y,.094),(x,y,.91),.082)
 limb((2.455+s*.188,y,1.394),(2.455+s*.234,y+.09,.908),.058)
box('Torso',(2.455,y,1.179),(.374,.249,.58),'guide',.091)
limb((2.455,y,1.44),(2.455,y,1.59),.075)
o=ball('Head',(2.455,y,1.623),.127,'guide');o.scale=(.78,.87,1)

