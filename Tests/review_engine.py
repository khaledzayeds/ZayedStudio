"""Boxes, touching stock, inclined panels, legacy scoring and face index."""
import FreeCAD as A,Part
import interference as I,flat_parts,face_ops
from shapely.geometry import box
V=A.Vector
d=A.newDocument()
def obj(x,y,z):
    o=d.addObject('Part::Feature','Plate')
    o.Shape=Part.makeBox(20,10,3,V(x,y,z))
    return o
a=obj(0,0,0)
b=obj(10,5,2)
c=obj(30,5,2)
rows=I.components([a,b,c])
values=[v for _,_,v in I.scan(rows)]
assert abs(values[0]-50)<1e-6 and values[1:]==[0,0],values
for o in (a,b):
    bb=o.Shape.BoundBox
    f=A.Placement(V(bb.XMin,bb.YMin,bb.ZMin),A.Rotation())
    row=rows[o.Name]
    rows[o.Name]=(*row[:3],(box(0,0,20,10),f,3))
assert abs(I.overlap(rows[a.Name],rows[b.Name])-50)<1e-6
for angle in (30,90,120):
    f=A.Placement(V(5,4,1),A.Rotation(V(1,0,0),angle))
    b.Shape=Part.makeBox(20,10,3)
    b.Placement=f
    row=I.components([b])[b.Name]
    actual=I.overlap(rows[a.Name],(*row[:3],(box(0,0,20,10),f,3)))
    expected=a.Shape.common(b.Shape).Volume
    assert expected>0 and abs(actual-expected)<1e-5,(angle,actual,expected)
idx=face_ops.FaceIndex()
assert face_ops.nearest(a,(5,5,3),idx)=='Face6'
a.Placement=A.Placement(V(0,0,9),A.Rotation())
assert face_ops.nearest(a,(5,5,12),idx)=='Face6'
try:face_ops.nearest(a,(5,5,3),idx)
except ValueError:pass
else:raise AssertionError('Stale index')
mark=d.addObject('Part::Feature','Score')
mark.addProperty('App::PropertyString','LaserOperation')
mark.LaserOperation='Score'
mark.Shape=Part.makePolygon([V(1,1,3),V(2,1,3)])
try:flat_parts.extract([a,mark],3)
except ValueError as e:assert 'alignment' in str(e)
else:raise AssertionError('Orphan engraving dropped')
print('PASS END')
