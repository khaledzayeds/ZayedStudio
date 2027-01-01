"""Nested rigid links, motion on a descendant, invalidation and persistence."""
import FreeCAD as A, Part
from pathlib import Path
import component_motion as M, interference as I, face_mate as F
from unittest.mock import patch
V=A.Vector
d=A.newDocument()
d.UndoMode=1
def piece(name,x):
    o=d.addObject('Part::Feature',name)
    o.Shape=Part.makeBox(10,8,3,V(x,0,0))
    return o
a,b,c,e=[piece(name,i*15) for i,name in enumerate(['Leader','Post','Lamp','Outside'])]
def face(o,z):
    return o,next('Face%d'%i for i,f in enumerate(o.Shape.Faces,1) if f.normalAt(0,0).z==z)
m=F.apply(face(b,1),face(c,-1),[0]*4)
r=M.link(a,b)
assert M.root(m)==a and len(M.branch(a))==3
for base,src in [(m,a),(a,r),(a,a)]:
    try:M.link(base,src)
    except ValueError:pass
    else:raise AssertionError('Cycle or duplicate')
params=[12,-7,3,0,0,90]
center=a.Shape.BoundBox.Center
start=m.Shape.BoundBox.Center
goal=M.shift(center,params).multVec(start)
lead=M.apply(m,params)
def check(pos):
    assert (m.Shape.BoundBox.Center-pos).Length<1e-6,(m.Shape.BoundBox.Center,pos)
check(goal)
d.undo()
d.recompute()
check(start)
d.redo()
d.recompute()
check(goal)
path=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(path)
A.closeDocument(d.Name)
d=A.openDocument(path)
m=d.FaceMate
check(goal)
M.apply(m,[0]*6)
check(start)
objs=M.branch(M.root(m))+[d.Outside]
cache=I.ScanCache()
first=list(cache.run(objs))
with patch.object(I,'overlap',wraps=I.overlap) as calls:
    assert list(cache.run(objs))==first and calls.call_count==0
    d.Outside.Placement=A.Placement(V(-45,0,0),A.Rotation()).multiply(d.Outside.Placement)
    d.recompute()
    results=list(cache.run(objs))
    assert calls.call_count==3 and max(v for a,b,v in results)>0,(calls.call_count,results)
    assert results[4:]==list(I.scan(I.components(objs)))
# Separate the two prismatic pieces along their common axis despite overlapping boxes.
from shapely.geometry import box
from shapely.ops import unary_union
f=A.Placement()
g=A.Placement(V(0,1,0),A.Rotation(V(1,0,0),90))
p=unary_union([box(0,0,2,2),box(8,0,10,2)])
q=box(3,0,7,2)
def row(poly,frame):
    return ((0,0,0),(10,2,2),None,(poly,frame,2))
with patch.object(I,'compact',side_effect=AssertionError('Missed fast rejection')):
    assert I.overlap(row(p,f),row(q,g))==0
print('PASS END')
