"""All instances participate in persistent boolean operations."""
import FreeCAD as A, Part
import body_ops as B, body_pattern as P
from pathlib import Path

for op in ('Union','Subtract','Intersect','Slot'):
    d=A.newDocument()
    d.UndoMode=1
    def box(dx,dy,dz):
        o=d.addObject('Part::Feature','Box')
        o.addProperty('App::PropertyBool','InsertedSolid')
        o.InsertedSolid=True
        o.Shape=Part.makeBox(dx,dy,dz)
        return o
    base=box(40,10,2)
    seed=box(4,4,5)
    pattern=P.apply(seed,'Linear',dict(Delta=A.Vector(10,0,0),Count=3,Rows=1,RowStep=A.Vector()))
    result=B.combine(op,base,pattern)
    def verify(o,n):
        expected={'Union':800+48*n,'Subtract':800-32*n,'Slot':800-32*n,'Intersect':32*n}
        assert o.Shape.isValid() and abs(o.Shape.Volume-expected[op])<1e-6
        assert len(o.Shape.Solids)==(n if op=='Intersect' else 1)
    verify(result,3)
    name=result.Name
    path=str(Path(__file__).with_suffix('.FCStd'))
    d.saveAs(path)
    A.closeDocument(d.Name)
    d=A.openDocument(path)
    result=d.getObject(name)
    verify(result,3)
    result.Tool.Count=4
    d.recompute()
    verify(result,4)
    A.closeDocument(d.Name)
print('PASS END')
