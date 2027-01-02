"""Associative double support, free placement, rollback and persistent references."""
import FreeCAD as A,Part,context_parts as CP,component_motion as CM
from pathlib import Path
V=A.Vector
d=A.newDocument()
d.UndoMode=1
def bar(y):
    return Part.makeBox(40,3,20,V(0,y,0))
a,b,top=CP.insert(d,[('Bar A',bar(0)),('Bar B',bar(24)),('Cover',Part.makeBox(50,32,3))],V())
def up(o):
    return o,next('Face%d'%i for i,f in enumerate(o.Shape.Faces,1) if f.normalAt(0,0).z>.99)
refs=[up(a),up(b)]
cover=CM.attach(top,refs,False)
assert CM.seated(cover)
assert abs(cover.Shape.BoundBox.ZMin-20)<1e-7
assert abs(cover.Shape.BoundBox.XMin+5)<1e-7
for invalid in [[up(a),up(a)],[up(cover),up(b)]]:
    try:CM.attach(cover,invalid)
    except ValueError:pass
    else:raise AssertionError('accepted bad reference')
try:CM.apply(cover,[0]*6)
except ValueError:pass
else:raise AssertionError('lost association')
params=CM.values(cover)
CM.apply(cover,params,detach=True)
assert not CM.seated(cover)
d.undo()
d.recompute()
assert CM.seated(cover)
path=Path(__file__).with_suffix('.FCStd')
d.saveAs(str(path))
name=cover.Name
A.closeDocument(d.Name)
d=A.openDocument(str(path))
cover=d.getObject(name)
assert len(CM.seat_refs(cover))==2
assert abs(cover.Shape.BoundBox.ZMin-20)<1e-6
print('PASS END')
