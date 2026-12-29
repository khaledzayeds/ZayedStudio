"""Generate a small editable demo and verify both pattern links after reopening."""
import FreeCAD as A, Part
from pathlib import Path
import model as M, sketch_chain as K, sketch_shapes as S, foundation as F, sketch_ops as X
d=A.newDocument('Rosette')
d.UndoMode=1
s=M.sketch(d)
F.append(s,'Rectangle',(-80,-80),(80,80))
petal=S.curve('Bezier',[(20,0),(57,32),(79,-25),(20,0)])
seed=s.addGeometry(petal)
X.check(s)
S.apply(s,[seed],dict(kind='Circular',count=8,x=0,y=0,angle=360))
hole=s.GeometryCount
F.append(s,'Circle',(-60,-68),(-57,-68))
X.check(s)
S.apply(s,[hole],dict(kind='Linear',count=5,x=30,y=0,angle=360))
s.addGeometry(S.curve('Spline',[(0,12),(9,5),(10,-6),(0,-12),(-10,-6),(-9,5),(0,12)]))
X.check(s)
pad=M.solid(s,False,5)
assert pad.Shape.isValid() and len(pad.Shape.Solids)==1
path=Path(__file__).parent/'Rosette23.FCStd'
d.saveAs(str(path))
A.closeDocument(d.Name)
d=A.openDocument(str(path))
d.UndoMode=1
s=d.Sketch
def volume():return d.Body.Shape.Volume
v=volume()
S.edit_pole(s,seed,2,52,28)
assert abs(volume()-v)>1
assert abs(s.Geometry[seed+4].getPole(2).x+52)<.001
v=volume()
K.dimension(s,hole,8)
assert abs((v-volume())-5*5*7*3.14159265)<.01
print('PASS curve and circle changes propagated to both arrays after reopen',volume())
print('PASS END')
