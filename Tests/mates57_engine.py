"""Measure relation geometry, including replay and legacy editing."""
import FreeCAD as A, Part, face_mate as F, mate_rules as R
from pathlib import Path
V=A.Vector
d=A.newDocument()
d.UndoMode=1
def solid(shape):
    o=d.addObject('Part::Feature','Block')
    o.Shape=shape
    d.recompute()
    return o

def face(o,z):
    return o,next('Face%d'%i for i,f in enumerate(o.Shape.Faces,1)
                  if isinstance(f.Surface,Part.Plane) and abs(f.normalAt(0,0).z-z)<1e-6)

a=solid(Part.makeBox(100,100,4))
b=solid(Part.makeBox(24,14,6))
base,part=face(a,1),face(b,-1)
for kind,angle,gap in [('Coincident',0,0),('Parallel',0,5),('Distance',0,8),('Angle',35,1),('Perpendicular',90,0)]:
    import math
    s=F.pose(base,part,[0,0,gap,0],kind=kind,tilt=angle)
    assert abs(s.BoundBox.ZMin-4-gap)<1e-5,(kind,s.BoundBox)
    assert abs(s.getElement(part[1]).normalAt(0,0).z+math.cos(math.radians(angle)))<1e-6
assert abs(F.pose(base,face(b,1),[0,0,10,0],flip=True).BoundBox.ZMax-14)<1e-6
c=solid(Part.makeCylinder(4,16))
side=next('Face%d'%i for i,f in enumerate(c.Shape.Faces,1) if isinstance(f.Surface,Part.Cylinder))
s=F.pose(base,(c,side),[0]*4,kind='Tangent')
assert abs(s.BoundBox.ZMin-4)<1e-6
for kind,k in [('Point','Vertex'),('Edge','Edge')]:
    key=next(k+str(i) for i,el in enumerate(getattr(a.Shape,'Vertexes' if kind=='Point' else 'Edges'),1)
             if el.BoundBox.ZMin>3)
    target=next(k+str(i) for i,el in enumerate(getattr(b.Shape,'Vertexes' if kind=='Point' else 'Edges'),1)
                if el.BoundBox.ZMax<1)
    s=F.pose((a,key),(b,target),[0]*4,kind=kind,flip=True)
    assert s.getElement(target).distToShape(a.Shape.getElement(key))[0]<1e-6
print('PASS orientation, distance, tilt, external cylinder and reference contacts')
key=face(a,-1)[1]
x=solid(Part.makeBox(12,10,3))
link=face(x,-1)
for kind in R.CENTER:
    s=F.pose(base,link,[160,0,0,0],kind=kind,other=(key,face(x,1)[1]))
    assert abs(s.BoundBox.Center.z-2)<1e-6
try:F.pose(base,part,[160,0,0,0],kind='Width',other=(key,face(b,1)[1]))
except ValueError:pass
else:raise AssertionError('Oversize')
m=F.apply(base,part,[0,0,1,0],kind='Angle',tilt=25)
F.apply(base,part,[0,0,2,0],m,kind='Angle',tilt=60)
assert m.Inclination==60
d.undo()
assert d.FaceMate.Inclination==25
path=str(Path(__file__).with_suffix('.FCStd'))
d.saveAs(path)
A.closeDocument(d.Name)
d=A.openDocument(path)
d.FaceMate.touch()
d.recompute()
assert R.options(d.FaceMate)[:2]==('Angle',25.) and 'Invalid' not in d.FaceMate.State
assert abs(d.FaceMate.Shape.BoundBox.ZMin-5)<1e-5
print('PASS END')
