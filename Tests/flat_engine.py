import FreeCAD as A
import Part
from pathlib import Path
import flat_parts as F
from Core import flat_layout as L

base=Part.makeBox(100,70,4)
axis=A.Vector(0,0,1)
plate=base.cut(Part.makeCylinder(6,4,A.Vector(15,15,0)))
plate.rotate(A.Vector(),A.Vector(1,0,0),90)
p=F.profile(plate,'plate',4)
assert len(p[1])==2 and abs(p[2]*p[3]-7000)<1e-4,p[2:]
for shape in (base.cut(Part.makeCylinder(5,2,A.Vector(15,15,0))),Part.makeBox(30,25,5),Part.makeSphere(5)):
    try:F.profile(shape,'reject',4)
    except ValueError:pass
    else:raise AssertionError('invalid plate accepted')
for size in (1,2,5):
    parts=L.pack([p]*size,320,240,3)
    for i,(_,_,(a,b,c,d)) in enumerate(parts):
        assert 3<=a<c<=317 and 3<=b<d<=237
        for _,_,(x,y,u,v) in parts[:i]:
            assert c+3<=x or a>=u+3 or d+3<=y or b>=v+3
try:L.pack([p],50,40,1)
except ValueError:pass
else:raise AssertionError('sheet overflow')
for ext in ('.dxf','.svg'):
    path=Path(__file__).with_suffix(ext)
    L.write(path,parts,320,240)
    assert path.read_text().count('LWPOLYLINE' if ext=='.dxf' else '<polygon')==10
print('PASS END')
