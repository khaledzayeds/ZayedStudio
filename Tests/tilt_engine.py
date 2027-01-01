"""Check a 3D panel's pivot, score frame and manufacturing coordinates."""
import FreeCAD as A,Part
import vector_panels as P, flat_parts
from pathlib import Path
V=A.Vector
p=Path(__file__).with_suffix('.svg')
p.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="60mm" height="40mm" viewBox="0 0 60 40"><path d="M 2 2 H 58 V 38 H 2 Z"/><path d="M 5 5 L 17 12"/></svg>')
data,=P.read(p)
d=A.newDocument()
d.UndoMode=1
panel,=P.make(d,[(dict(data,tilt=[35,-55]),'Test','XY',(9,5,12),23)],3,False)
def check(o,origin,rotation):
    n=rotation.multVec(V(0,0,1))
    center=V(*origin)
    assert (o.Shape.Solids[0].CenterOfMass-center-n*1.5).Length<1e-5
    frame,lines=P.marked_face(o)
    assert (frame.Rotation.multVec(V(0,0,1))-n).Length<1e-6 and len(lines)==1
    assert all(abs((frame.multVec(V(x,y,0))-center).dot(n)-3)<1e-5 for x,y in lines[0])
    part,=flat_parts.extract([o],3)
    from shapely.geometry import Polygon
    area=Polygon(part[1][-1]).area
    assert len(part[1].marks)==1 and abs(area-56*36)<.01,(part[1].marks,area)
rot=A.Rotation(V(1,0,0),35).multiply(A.Rotation(V(0,1,0),-55))
check(panel,(9,5,12),rot)
P.relocate(panel.VectorProfile,'XY',(1,2,3),0,[0,0])
check(panel,(1,2,3),A.Rotation())
d.undo()
check(panel,(9,5,12),rot)
name=panel.Name
file=str(p.with_suffix('.FCStd'))
d.saveAs(file)
A.closeDocument(d.Name)
d=A.openDocument(file)
check(d.getObject(name),(9,5,12),rot)
print('PASS END')
