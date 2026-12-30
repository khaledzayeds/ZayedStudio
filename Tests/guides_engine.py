"""Measure all three guide rails and check linked sweep edits and pattern rejection."""
import FreeCAD as A, Part
import zayed_forms as F,body_pattern as B
import math
from pathlib import Path

V=A.Vector
d=A.newDocument()
d.UndoMode=1
pts=[V(x,y,z) for x in [0,10,25,30] for y,z in [(-5,0),(0,x/8),(8,1)]]
surface=F.change(d,'Guided patch',points=pts,angle=0,thickness=0)
face=surface.Shape.Faces[0]
for j in range(3):
    c=Part.BezierCurve()
    c.setPoles(pts[j::3])
    for u in [0,.15,.5,.9,1]:
        assert face.valueAt(u,j*.5).distanceToPoint(c.value(u))<1e-6
part=F.change(d,'Thicken',[surface],thickness=.3)
old=part.Shape.Volume
pts[4]=V(10,0,6)
F.change(d,'Guided patch',points=pts,angle=75,thickness=0,obj=surface)
assert abs(old-part.Shape.Volume)>.1 and part.Shape.isValid()
path=F.change(d,'Polyline 3D',points=[V(),V(0,0,30)])
tube=F.change(d,'Round sweep',[path],thickness=4)
assert abs(tube.Shape.Volume-120*math.pi)<.0001
for deg in (360,180,-270):
    try:B.build(tube,'Circular',dict(Axis=2,Degrees=deg,Pivot=V(),UseCenter=False,Count=4))
    except ValueError as e:assert 'overlap' in str(e)
    else:raise AssertionError('Accepted overlap')
file=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(file)
A.closeDocument(d.Name)
d=A.openDocument(file)
F.change(d,'Polyline 3D',points=[V(),V(0,0,60)],obj=d.ZPolyline3D)
assert abs(d.ZRoundsweep.Shape.Volume-240*math.pi)<.0001
print('PASS END')
