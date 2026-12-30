group('08 Console')
console=empty('Console',(2.95,-2.95,0))
box('Base',(0,0,.062),(.509,.467,.124),'iron',.016)
box('Pillar',(0,0,.536),(.341,.261,.854),'iron',.027)
cyl('Target',(0,0,1.412),.204,.105,'brass',Y)
cyl('Enamel',(0,-.061,1.412),.171,.021,'face',Y)
if not draft:run('panel')
for o in col.objects:
 if not o.parent and o!=console:o.parent=console
console.rotation_euler.z=-pi/4

