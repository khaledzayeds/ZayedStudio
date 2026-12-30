import FreeCAD as A
import math
from pathlib import Path
import vector_panels as P
from Core import flat_layout as L

d=A.newDocument()
d.UndoMode=1
file=Path(__file__)
circle=[(15+4*math.cos(i*math.pi/16),15+4*math.sin(i*math.pi/16)) for i in range(32)]
parts=[('plate',[circle,[(0,0),(40,0),(40,30),(0,30)]],40,30),
       ('triangle',[[(0,0),(30,0),(0,20)]],30,20)]
for ext in ('.svg','.dxf'):
    path=file.with_suffix(ext)
    L.write(path,L.pack(parts,150,100,3,False),150,100)
    profiles=P.read(path)
    assert len(profiles)==2 and sorted(len(p['paths']) for p in profiles)==[1,2]
profiles.sort(key=lambda p:len(p['paths']))
items=P.make(d,[(profiles[0],'Triangle','XZ',(10,20,30),90),(profiles[1],'Plate','YZ',(60,20,30),0)],3,True)
assert abs(items[0].Shape.Volume-900)<1e-5
assert abs(items[0].Shape.BoundBox.YMin-17)<1e-5
assert abs(items[1].Shape.BoundBox.XMax-63)<1e-5
P.relocate(items[1].VectorProfile,'XY',(30,40,50),90)
assert abs(items[1].Shape.BoundBox.ZMax-53)<1e-5
d.undo()
assert abs(items[1].Shape.BoundBox.XMax-63)<1e-5
d.undo()
assert not d.Objects
d.redo()
assert len(d.Objects)==4
import body_ops as B,dimension_link as D
parts=B.available(d)
assert len(parts)==2
fields=list(D.fields(d))
assert len(fields)==2
D.set_link(fields[1],fields[0])
assert parts[1].Depth.Value==3 and D.expression(fields[1])
parts[0].Depth=4
d.recompute()
assert parts[1].Depth.Value==4
print('PASS END')
