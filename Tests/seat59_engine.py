"""Generic seating and contact tests independent of the house sample."""
from types import SimpleNamespace
import FreeCAD as A,Part,component_motion as CM,smart_joint as J
V=A.Vector

def board(name,length,width,height,x=0,y=0,z=0):
    return SimpleNamespace(Name=name,Shape=Part.makeBox(length,width,height,V(x,y,z)))

def top(obj):
    return max(obj.Shape.Faces,key=lambda f:f.normalAt(0,0).z)

a=board('A',40,3,18)
b=board('B',40,3,18,0,30)
cover=board('Cover',50,36,3)
for angle in (0,31,-42,90):
    rot=A.Placement(V(12,8,10),A.Rotation(V(0,1,0),angle))
    refs=[top(o) for o in (a,b)]
    for face in refs:face.Placement=rot.multiply(face.Placement)
    for flush in (False,True):
        values=CM.seat_panel(cover,refs,flush)
        pose=CM.transform(cover,values)
        placed=cover.Shape.copy()
        placed.Placement=pose
        for face in refs:assert abs(placed.common(face).Area-120)<1.e-5
        centre=rot.inverse().multVec(placed.CenterOfMass)
        assert abs(centre.z-19.5)<1.e-6
        assert abs(centre.y-16.5)<1.e-6
        assert abs(centre.x-(20 if not flush else (25 if angle>0 else 15)))<1.e-6
for pair in [(a,a),(a,board('high',40,3,19,0,30)),(a,board('far',40,3,18,0,56))]:
    try:CM.seat_panel(cover,[top(x) for x in pair])
    except ValueError:pass
    else:raise AssertionError('invalid supports')
floor=board('Floor',60,60,3,-5,-5,-3-1e-12)
assert len(list(J.contacts([a,b,floor])))==2
floor.Shape.translate(V(0,0,-.001))
assert not list(J.contacts([a,b,floor]))
print('PASS END')
