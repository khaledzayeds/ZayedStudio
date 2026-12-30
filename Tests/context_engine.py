import FreeCAD as A,Part
from pathlib import Path
import math
import model as M, context_parts as CP, body_ops as B
import foundation

d=A.newDocument()
d.UndoMode=1
s=M.sketch(d)
M.profile(s,'box',(80,50))
p=M.solid(s,False,4)
hole=M.sketch(d,face=M.topface(p))
M.profile(hole,'circle',(25,20,10))
bore=M.solid(hole,True,5,False,True)
q=CP.project(*M.topface(bore))
assert len(q.Shape.Wires)==2
lid=M.solid(q,False,3)
def verify(width):
    assert abs(lid.Shape.Volume-(width*50-25*math.pi)*3)<1e-5,lid.Shape.Volume
    assert abs(lid.Shape.BoundBox.ZMin-p.Length.Value)<1e-5
verify(80)
M.resize(p,-1,6)
M.resize(s,9,120)
verify(120)
d.undo()
verify(80)
d.redo()
file=Path(__file__).with_suffix('.FCStd')
d.saveAs(str(file))
A.closeDocument(d.Name)
d=A.openDocument(str(file))
s,p,lid=d.Sketch,d.Pad,d.Pad001
verify(120)
M.resize(s,9,100)
verify(100)
other=A.newDocument()
other.UndoMode=1
visible=lambda doc:[doc.Pad001]
items=CP.read(file,other,visible)
assert A.ActiveDocument==other and d.Name in A.listDocuments()
a=CP.insert(other,items,A.Vector(0,0,20))[0]
assert abs(a.Shape.BoundBox.ZMin-26)<1e-5 and a in B.available(other)
assert abs(lid.Shape.BoundBox.ZMin-6)<1e-5
step=file.with_suffix('.step')
a.Shape.exportStep(str(step))
items=CP.read(step,other,visible)
b=CP.insert(other,items,A.Vector(0,0,20))[0]
assert abs(b.Shape.BoundBox.ZMin-46)<1e-5
other.undo()
assert len(other.Objects)==1
A.closeDocument(d.Name)
items=CP.read(file,other,visible)
assert len(A.listDocuments())==1
assert abs(items[0][1].Volume-(120*50-25*math.pi)*3)<1e-5
print('PASS END')
