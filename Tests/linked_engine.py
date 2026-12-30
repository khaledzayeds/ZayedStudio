import FreeCAD as A
from pathlib import Path
import model as M, body_ops as B, body_pattern as P, dimension_link as L


def fixture(d):
    s=M.sketch(d)
    M.profile(s,'box',(100,60))
    base=M.solid(s,False,3)
    b=B.new(d)
    q=M.sketch(d,plane='XZ',body=b)
    q.Placement=A.Placement(A.Vector(10,24,0),q.Placement.Rotation)
    M.profile(q,'box',(20,40))
    rib=M.solid(q,False,3)
    return base,rib


def test():
    d=A.newDocument()
    d.UndoMode=1
    base,rib=fixture(d)
    def field(o,k):
        return next(row for row in L.fields(d) if row[:2]==(o,k))
    L.set_link(field(rib,'Length'),field(base,'Length'))
    L.set_link(field(rib.Profile[0],'Constraints.Width'),field(base.Profile[0],'Constraints.Width'),.25,-5)
    copy=P.apply(M.owner(rib),'Instance',dict(Delta=P.V(50,0,0),Axis=2,Degrees=0,Pivot=P.V(),UseCenter=False))
    slot=B.combine('Slot',M.owner(base),M.owner(rib))
    slot2=B.combine('Slot',slot,copy)
    assert len(B.available(d))==3
    def check(t,width):
        assert abs(slot2.Shape.Volume-(width*60-2*(width*.25-5)*t)*t)<1e-5,slot2.Shape.Volume
        assert abs(copy.Shape.Volume-rib.Shape.Volume)<1e-5
        assert abs(rib.Length.Value-t)<1e-5
    check(3,100)
    M.resize(base,-1,4)
    sketch=base.Profile[0]
    M.resize(sketch,next(i for i,label,_,_ in M.dimensions(sketch) if label=='Width'),120)
    check(4,120)
    d.undo()
    check(4,100)
    d.redo()
    path=str(Path(__file__).with_suffix('.FCStd'))
    d.saveAs(path)
    A.closeDocument(d.Name)
    d=A.openDocument(path)
    base,rib,copy,slot2=d.Pad,d.Pad001,d.InstanceBody,d.Slot001
    check(4,120)
    M.resize(base,-1,5)
    check(5,120)
    L.set_link(field(rib,'Length'))
    M.resize(base,-1,4)
    assert rib.Length.Value==5
    print('PASS END')


if __name__=='__main__':test()
