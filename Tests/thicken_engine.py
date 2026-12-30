"""Signed offsets, linked body use and persistence on a measured planar reference."""
import FreeCAD as A, Part
from pathlib import Path
import zayed_forms as F, body_ops as B

d=A.newDocument()
d.UndoMode=1
points=[A.Vector(x,y,0) for x,y in [(0,0),(30,0),(30,20),(0,20)]]
outline=F.change(d,'Polyline 3D',points=points,closed=True)
panel=F.change(d,'Planar face',[outline])
for source,value in [(outline,2),(panel,0)]:
    try:F.change(d,'Thicken',[source],thickness=value)
    except ValueError:pass
    else:raise AssertionError('Invalid input accepted')
assert len(d.Objects)==2
part=F.change(d,'Thicken',[panel],thickness=2)
assert B.available(d)==[part] and abs(part.Shape.Volume-1200)<1e-6
z=part.Shape.CenterOfMass.z
F.change(d,'Thicken',[panel],thickness=-3,obj=part)
assert abs(part.Shape.Volume-1800)<1e-6 and z*part.Shape.CenterOfMass.z<0
d.undo()
d.recompute()
assert part.SignedThickness==2 and abs(part.Shape.Volume-1200)<1e-6
path=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(path)
A.closeDocument(d.Name)
d=A.openDocument(path)
part=d.ZThicken
F.change(d,'Polyline 3D',points=[A.Vector(p.x*2,p.y,0) for p in points],closed=True,obj=part.Sources[0].Sources[0])
assert abs(part.Shape.Volume-2400)<1e-6
print('PASS END')
