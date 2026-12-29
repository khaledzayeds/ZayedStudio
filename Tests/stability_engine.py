"""Regression checks for label identity, edge order and array collisions."""
import FreeCAD as A, Part
import model as M, sketch_ops as X, foundation as F, direct_edit as E, body_pattern as P
from types import SimpleNamespace
V=A.Vector
d=A.newDocument()
d.UndoMode=1
s=M.sketch(d)
F.append(s,'Rectangle',(0,0),(200,100))
for x in (20,80,175):F.append(s,'Circle',(x,20),(x+4,20))
X.check(s)
X.link_holes(s)
def key(name):return str(-1-next(j for j,c in enumerate(s.Constraints) if c.Name==name))
initial={'6':(10,20),key('EdgeRight'):(31,14),'4':(7,2),key('EdgeLeft'):(6,9)}
E.place(s,initial)
for indices in (4,[4,5]):
    X.modify(s,'Geometry',indices)
    assert E.slots(s)=={str(s.GeometryCount-1):(10,20),key('EdgeRight'):(31,14)},E.slots(s)
    d.undo();d.recompute()
    assert E.slots(s)==initial
X.modify(s,'Constraint',-1-int(key('EdgeLeft')))
assert E.slots(s)=={'6':(10,20),key('EdgeRight'):(31,14),'4':(7,2)}
print('PASS label retention and undo')
s=M.sketch(d)
for a,b in [((100,0),(0,0)),((0,0),(0,80)),((100,80),(100,0)),((0,80),(100,80))]:
    i=s.addGeometry(Part.LineSegment(V(*a,0),V(*b,0)))
    s.addConstraint(X.C('Block',i))
F.append(s,'Circle',(90,65),(94,65))
X.check(s)
assert X.link_holes(s)==1
assert (s.getPoint(4,3)-V(90,65,0)).Length<1e-6
assert {c.Name for c in s.Constraints}>={'EdgeTop','EdgeRight'}
print('PASS reordered and reversed lines')
src=SimpleNamespace(Shape=Part.makeBox(10,10,10),State=[])
cfg=dict(Count=8,Rows=4,Delta=V(10,0,0),RowStep=V(0,10,0))
assert len(P.build(src,'Linear',cfg).Solids)==32
for step in (V(21,9,0),V(-21,9,0),V(0,0,9)):
    try:P.build(src,'Linear',dict(cfg,RowStep=step))
    except ValueError as err:assert 'overlap' in str(err)
    else:raise AssertionError('Missed overlapping rows')
broken=d.addObject('Part::Feature','BrokenPattern')
broken.addProperty('App::PropertyString','PatternKind')
broken.PatternKind='Linear'
assert broken.Shape.isNull()
M.resize(s,-1-int(key('EdgeRight')),12)
assert abs(s.getPoint(4,3).x-88)<1e-6
broken.addProperty('App::PropertyLink','Source')
broken.Source=s
try:M.resize(s,-1-int(key('EdgeRight')),14)
except ValueError as err:assert 'spacing' in str(err)
else:raise AssertionError('Invalid dependent missed')
assert abs(s.getPoint(4,3).x-88)<1e-6
print('PASS unrelated error isolated, bad dependent rolled back')
print('PASS END')
