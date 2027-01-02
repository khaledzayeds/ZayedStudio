import FreeCAD as A, Part, context_parts as CP,assembly_ops as O,component_motion as CM
from pathlib import Path
V=A.Vector
d=A.newDocument()
d.UndoMode=1
def block(x):return Part.makeBox(10,4,7,V(x,0,0))
a,b,c=CP.insert(d,[('A',block(5)),('B',block(25)),('C',block(45))],V())
hits=list(O.path(a,[a,b,c],V(1,0,0),60,1))
assert hits[-1][0]==11 and hits[-1][1]==[b.Label]
assert not any(hit for _,hit in O.path(a,[a,b,c],V(0,0,1),50,1))
copies=O.pattern(a,'Linear',1,20,3)
assert len(copies)==2 and copies[-1].Shape.BoundBox.YMin==40
ring=O.pattern(a,'Circular',2,90,4)
assert abs(ring[0].Shape.BoundBox.YMin-5)<1e-6
m=O.pattern(a,'Mirror',0,0,2)[0]
assert abs(m.Shape.BoundBox.XMin+15)<1e-6
x=CP.insert(d,[('P',block(1))],V(30,0,0),'plate.step')[0]
link=CM.apply(x,[0,0,10,0,0,0])
CP.replace(x,Part.makeBox(15,10,5),'plate2.step')
assert abs(link.Shape.Volume-750)<1e-5 and link.Shape.BoundBox.XMin==30
d.undo()
assert abs(link.Shape.Volume-280)<1e-5
d.redo()
assert abs(link.Shape.Volume-750)<1e-5
print('PASS path, linear, circular, mirror and reload')
group=O.group(a,[b,c],'Test')
leader=CM.apply(group[0],[10,20,0,0,0,0])
assert len(CM.branch(leader))==3
assert abs(group[1].Shape.BoundBox.XMin-55)<1e-6
assert O.source(group[1])==c
p=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(p)
A.closeDocument(d.Name)
d=A.openDocument(p)
for o in d.Objects:
    if O.ours(o):o.touch()
d.recompute()
assert all('Invalid' not in obj.State for obj in d.Objects)
assert len([o for o in d.Objects if O.ours(o)])==6
print('PASS END')
