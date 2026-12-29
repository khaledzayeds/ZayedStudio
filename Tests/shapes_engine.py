import FreeCAD as A, Part
import math
from pathlib import Path
import model as M, foundation as F, sketch_ops as X, sketch_shapes as S, sketch_chain as K
V=A.Vector
for kind in S.CURVES:
    d=A.newDocument()
    d.UndoMode=1
    points=[(0,0),(30,60),(70,40),(0,0)]
    s=K.build(d,None,None,S.curve(kind,points))
    assert s.Shape.Wires[0].isClosed()
    S.apply(s,[0],dict(kind='Linear',count=3,x=150,y=0))
    S.edit_pole(s,0,2,36,54)
    assert abs(s.Geometry[2].getPole(2).x-336)<1e-5
    d.undo();d.recompute()
    assert abs(s.Geometry[0].getPole(2).x-36)>1e-5
    S.apply(s,[],None,S.groups(s)[0],True)
    X.modify(s,'Geometry',[1,2])
    pad=M.solid(s,False,5)
    old=pad.Shape.Volume
    S.edit_pole(s,0,2,44,80)
    assert pad.Shape.isValid() and abs(pad.Shape.Volume-old)>1
    print('PASS closed, repeated, edit, undo, extrude',kind)
    A.closeDocument(d.Name)
d=A.newDocument()
d.UndoMode=1
s=M.sketch(d)
F.append(s,'Rectangle',(-100,-100),(100,100))
F.append(s,'Circle',(50,0),(54,0))
X.check(s)
params=dict(kind='Circular',count=6,x=0,y=0,angle=360)
S.apply(s,[4],params)
assert s.GeometryCount==10
pad=M.solid(s,False,10)
assert abs(pad.Shape.Volume-10*(40000-6*16*math.pi))<.001
path=Path(__file__).parent/'Wheel23.FCStd'
d.saveAs(str(path));A.closeDocument(d.Name)
d=A.openDocument(str(path))
d.UndoMode=1
s=d.Sketch
K.dimension(s,4,12)
assert all(abs(g.Radius-6)<1e-6 for g in s.Geometry[4:])
S.apply(s,[],dict(params,count=8),S.groups(s)[0])
assert abs(d.Body.Shape.Volume-10*(40000-8*36*math.pi))<.001
d.undo();d.recompute()
assert s.GeometryCount==10
try:S.apply(s,[],dict(params,x=50),S.groups(s)[0])
except ValueError:pass
else:raise AssertionError('Center duplicate accepted')
assert s.GeometryCount==10
print('PASS linked hole pattern after reopen, count edit, rollback')
s=M.sketch(A.newDocument())
s.addGeometry(Part.LineSegment(V(0,0),V(10,0)))
s.addGeometry(Part.Arc(V(10,0),V(15,5),V(20,0)))
X.check(s)
S.apply(s,[0,1],dict(kind='Circular',count=3,x=0,y=0,angle=-180))
assert (s.Geometry[2].EndPoint-V(0,-10)).Length<1e-5
assert s.GeometryCount==6
print('PASS END')
