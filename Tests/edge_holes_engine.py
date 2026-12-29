import FreeCAD as A
import model as M, foundation as F, sketch_ops as X
from pathlib import Path
import math

d=A.newDocument()
d.UndoMode=1
s=M.sketch(d)
F.append(s,'Rectangle',(10,-10),(210,90))
for x in (35,185):
    for y in (10,70):F.append(s,'Circle',(x,y),(x+4,y))
X.check(s)
pad=M.solid(s,False,10)
assert X.link_holes(s)==4
assert s.DoF==0
d.undo();d.recompute()
assert len([c for c in s.Constraints if c.Name.startswith('Center')])==8
d.redo();d.recompute()
def change(name,n):
    M.resize(s,next(i for i,c in enumerate(s.Constraints) if c.Name==name),n)
def verify(w,h):
    for i,(x,y) in enumerate([(35,10),(35,h-30),(w-15,10),(w-15,h-30)],4):
        assert (s.getPoint(i,3)-A.Vector(x,y,0)).Length<1e-5
    assert abs(d.Body.Shape.Volume-(w*h-64*math.pi)*10)<.001
    print('PASS positions and volume',w,h,d.Body.Shape.Volume)
change('Width',300)
change('Height',150)
verify(300,150)
path=Path(__file__).parent/'EdgeHoles.FCStd'
d.saveAs(str(path))
A.closeDocument(d.Name)
d=A.openDocument(str(path))
s=d.Sketch
change('Width',250)
verify(250,150)
change('EdgeRight',30)
assert abs(s.getPoint(6,3).x-230)<1e-6
other=A.newDocument()
other.UndoMode=1
s=M.sketch(other)
F.append(s,'Rectangle',(0,0),(100,60))
F.append(s,'Circle',(80,50),(84,50))
F.append(s,'Circle',(105,20),(109,20))
X.check(s)
try:X.link_holes(s)
except ValueError:pass
else:raise AssertionError('Outside circle accepted')
assert not any(c.Name.startswith('Edge') for c in s.Constraints)
assert X.link_holes(s,4)==1
change('Width',140)
assert abs(s.getPoint(4,3).x-120)<1e-6 and abs(s.getPoint(5,3).x-105)<1e-6
assert X.link_holes(s)==1
assert s.DoF==0
print('PASS invalid batch, single selection and mixed batch')
print('PASS END')
