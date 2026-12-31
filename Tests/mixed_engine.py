"""Preserve mixed sheet paths in local panel coordinates across placement changes."""
import FreeCAD as A,vector_panels as P,flat_parts
from Core import flat_layout as L
from pathlib import Path
import math,ezdxf
source=Path(__file__)
parts=[('one',L.Contours([[(3,3),(5,3),(5,5),(3,5)],[(0,0),(40,0),(40,25),(0,25)]],
                         [[(1,10),(20,10)],[(20,10),(22,12)],[(10,15),(15,15),(15,18),(10,15)]]),40,25),
       ('two',L.Contours([[(0,0),(18,0),(18,15),(0,15)]],[[(3,3),(3,14)]]),18,15)]
for ext in ['.svg','.dxf']:
    path=source.with_suffix(ext)
    L.write(path,L.pack(parts,150,100,2,False),150,100)
    rows=P.read(path)
    rows.sort(key=lambda r:-r['width'])
    assert [(len(r['paths']),len(r['scores'])) for r in rows]==[(2,3),(1,1)],rows
    d=A.newDocument()
    d.UndoMode=1
    a,b=P.make(d,[(rows[0],'Plate','XY',(0,0,0),0),(rows[1],'Rib','XZ',(15,1,4),25)],3,False)
    s=a.VectorProfile
    P.relocate(s,'YZ',(20,30,40),90)
    frame,marks=P.marked_face(a)
    p=frame.multVec(A.Vector(*marks[0][0],0))
    assert abs(p.x-23)<1e-6 and abs(a.Shape.Volume-2988)<1e-6
    file=source.with_suffix('.FCStd')
    names=[a.Name,b.Name]
    d.saveAs(str(file))
    A.closeDocument(d.Name)
    d=A.openDocument(str(file))
    objs=[d.getObject(n) for n in names]
    try:flat_parts.extract(objs,4)
    except ValueError:pass
    else:raise AssertionError('thickness')
    job=flat_parts.extract(objs,3,.2)
    assert abs(job[0][2]-25.2)<1e-5
    assert math.dist(job[0][1].marks[0][0],(15.1,1.1))<1e-5
    L.write(path,L.pack(job,150,100,2),150,100)
    assert sum(len(r['scores']) for r in P.read(path))==4
    A.closeDocument(d.Name)
# Two adjacent open paths on a neutral layer remain two score operations.
path=source.with_suffix('.dxf')
doc=ezdxf.new('R2010',units=4)
ms=doc.modelspace()
ms.add_lwpolyline([(0,0),(25,0),(25,20),(0,20)],close=True)
ms.add_line((1,1),(2,2))
ms.add_line((2,2),(3,2))
doc.saveas(path)
assert len(P.read(path)[0]['scores'])==2
for name,pts in [('CUT','3,3 6,6'),('score','2,2 22,4'),('score','2,2 14,14')]:
    path=source.with_suffix('.svg')
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg"><rect width="20" height="20"/><rect x="8" y="8" width="4" height="4"/><polyline id="{name}" points="{pts}"/></svg>')
    try:P.read(path)
    except ValueError:pass
    else:raise AssertionError('unsafe path')
print('PASS END')
